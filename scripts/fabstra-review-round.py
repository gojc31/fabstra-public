#!/usr/bin/env python3
"""fabstra-review-round.py - the mechanical steps of one API-seat review round (T11, 2026-11-17).

The lead keeps the judgment (rulings, the prior-findings text, which seats); this script does the
repeated steps: build the next round's review spec from the previous one, write the diff, confirm the
subscription seats are out of quota, launch GPT-6.2 Sol / GPT-6.2 Astra / GPT-6.1 Sol on the API seat
(8319) at the chosen effort, and pull the report and the token line out of the result JSON. Standard
library only; never prints a key.

  build   --base SPEC --out NEW [--task-line PREFIX=TEXT ...] [--prior FILE] [--context FILE]
          [--tail-section NAME=FILE ...]
          Sections: <task>, optional <build_spec> / <prior_findings>, <context>, and the TAIL from the
          LAST line that is exactly <review_scope> to the end. Tag lines are whole lines; <context> ends
          at the last </context> line before the tail, so tag strings inside a diff never cut the spec.
          --tail-section replaces the body of a tail section (e.g. review_scope) the way --context does.
          Exit 2: bad spec, missing --task-line prefix, tail section absent, or NEW is SPEC.
  diff    --snapshot DIR --root ROOT --out FILE [--snapshot-layout flat|tree] FILES...
          Unified diff (CR stripped, a/ b/ labels, 3 lines context) of DIR/<path> vs ROOT/<path>;
          default layout tries DIR/<relpath>, then DIR/<basename> (printed as "<- snapshot/<basename>
          (flat)"). Not in the snapshot: "=== NEW FILE <path> ===" + full text. Exit 2: two listed
          files resolve to one snapshot file, or a flat match's basename is shared by listed paths.
  growth  --root REPO --base COMMIT [--round1 "LINE"] [PATH ...]      git: whole repo, or only the PATHs
          --root DIR --snapshot DIR [--round1 "LINE"] FILE ...        non-git: the listed files
          Lines added since the build start, committed or not, untracked files included, a move as a
          move: "growth base=<sha12|snapshot> loc=<prod>+<test> removed=<prod> files=<n>". PATHs are
          files or folders relative to the repo's top level. Not counted: .fabstra/, lockfiles, binaries.
          --round1 takes an earlier growth line whole (its round1= value, else its production loc) and
          adds "round1=<N> grew=<+d> (<p>%) continue|STOP"; STOP = production grew by more than 100
          lines AND more than 50%, followed by the 5 production files with the most added lines.
          The repo, its index and its object store are never written. Exit: 0 counted or continue,
          3 STOP, 2 bad input or any git failure.
  quota   [--models gpt-6.3-astra] [--retry-wait 60] [--probe-timeout 120] [--port N (ignored)]
          Native Codex homes, not the proxy (8317 retired 2026-12-03). Eligible homes: ~/.codex-<name> for
          the names in ~/.codex-fast-pin homes= (while until= has not passed, PHT), then .codex-pro, .codex
          and .codex-biz - de-duplicated, only those with an auth.json; a home whose /codex/usage call
          answers 401 is revoked, reported and left out. Per home x model: `codex exec
          --skip-git-repo-check -s read-only -m <model> -c model_reasoning_effort=low "Reply with exactly:
          PROBE-OK"` with CODEX_HOME=<home> CODEX_DIRECT=1 and no CODEX_ROUTER, no shell, cwd = a
          fresh empty temp dir, --probe-timeout s; prints "<home> <model> ok|quota|unknown" (never the
          output text). ok = exit 0 and a stdout line exactly PROBE-OK; quota = non-zero exit and
          the terminal error line in an account-quota form (QUOTA_PATTERNS); else unknown
          (timeout too). homes= is comma- and/or space-separated and until= whitespace-stripped,
          as codex-fast-home reads them.
          Default models: the GPT-6.2 pair FabStra runs; --models takes any id as a diagnostic input.
          Exit 1 as soon as a probe is ok -> use the subscription; when every probe is quota, wait
          --retry-wait s and probe again; exit 0: quota on both rounds -> API seat allowed; exit 2: any
          unknown, or no eligible home. /usage is never availability evidence for the 6.2 models.
  launch  --spec FILE --jc-go "<JC's words>" --native-checked [--model gpt-6.3-astra] [--effort xhigh] [--timeout 1800]
          [--max-turns 30] [--skip-quota]
          --model gpt-6.3-astra; --effort low|medium|high|xhigh|max.
          claude runs as --model <model>-<effort> --effort <effort>: 8319 serves only effort-suffixed ids,
          each pinned to its reasoning effort by a payload rule, because the proxy drops a client-side
          effort on this path (OpenAI would run its default, medium). 8319 also still serves the deprecated
          plain gpt-6.1-sol with no effort rule (OpenAI default effort) for older launch lines; launch never
          sends it. Context: CLAUDE_CODE_MAX_CONTEXT_TOKENS 500000 for Sol, 272000 for Astra.
          --native-checked (the lead ran codex-fast-home: exit 3) is required unless --skip-quota.
          quota (stop on non-zero), start-api-proxy.ps1 with OPENAI_API_PROXY_PORT=8319 (an inherited
          value is ignored, one line says so; its output is captured and redacted; failure -> exit 3),
          claude -p on 8319 with stdin = FILE and stdout+stderr -> FILE.out, FILE.out redacted in place
          once claude is gone, then extract. The wall timeout, Ctrl-C or any error during the wait kills
          the whole process tree. Exit: extract's 4 first; else 5 when claude exited non-zero, 6 on the
          wall timeout (the findings and the api-seat line are still written); 130 on Ctrl-C (no
          extract). Findings: -findings-sol.md for Sol, -findings-astra.md for Astra. Never starts 8317,
          never stops 8319.
  extract --out FILE.out [--findings PATH]
          Writes the result text (default: FILE.out with .md.out -> -findings-sol.md) and prints one
          api-seat line for RUN.md. Only top-level JSON values count: a value starts at column 0 or
          right after another value on its line, and is skipped whole. Exit 4: no result JSON, is_error,
          subtype not success, empty result, or a top-level value cut short (trailing undecodable JSON).
Every printed or written string, argparse errors included, has the proxy key and any sk- key replaced by ***.
"""
from __future__ import annotations

import argparse
import difflib
import fnmatch
import json
import os
import posixpath
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

HEAD_TAGS = ("task", "build_spec", "prior_findings")
DEFAULT_PORT = 8317
# the subscription model FabStra runs (2026-12-12); legacy 6.2/6.1/6.0 ids are retired
DEFAULT_MODELS = ["gpt-6.3-astra"]
API_PORT = 8319
# launch on 8319: the upstream model and efforts the proxy serves as <model>-<effort> ids
API_MODELS = ("gpt-6.3-astra",)
API_EFFORTS = ("low", "medium", "high", "xhigh", "max")
API_CONTEXT = {"gpt-6.3-astra": "272000"}
START_API_PROXY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "start-api-proxy.ps1")
# the only form names quota ever prints (plus http_<status>)
_SK_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{16,}")
_OPEN_RE = re.compile(r"^<([A-Za-z_][A-Za-z0-9_]*)>$")
_IS_WINDOWS = os.name == "nt"
_SIGKILL = getattr(signal, "SIGKILL", 9)
_SECRETS = []  # literal strings redacted from every printed or written string

# process, kill and wait seams (tests replace them)
_run = subprocess.run
_popen = subprocess.Popen
_killpg = getattr(os, "killpg", None)
_sleep = time.sleep


class SpecError(Exception):
    pass


# ---------------------------------------------------------------- redaction

def _set_secrets(keys):
    _SECRETS[:] = [k for k in keys if isinstance(k, str) and len(k) >= 6]


def _add_secret(key):
    if isinstance(key, str) and len(key) >= 6 and key not in _SECRETS:
        _SECRETS.append(key)


def _load_secrets():
    """The proxy key, when one is configured, for redaction only; never an error here."""
    try:
        _set_secrets([proxy_key()])
    except (SpecError, ValueError):
        _set_secrets([])


def _redact(text):
    text = str(text)
    for k in _SECRETS:
        text = text.replace(k, "***")
    return _SK_RE.sub("***", text)


def _say(msg, err=False):
    print(_redact(msg), file=sys.stderr if err else sys.stdout, flush=True)


def _say_lines(data, err=False):
    """Every non-blank line of a captured child stream (bytes, str or None) through _say."""
    if not data:
        return
    if isinstance(data, bytes):
        data = data.decode("utf-8", errors="replace")
    for line in data.splitlines():
        if line.strip():
            _say(line.rstrip(), err=err)


def _redact_file(path):
    """Rewrite path with every secret replaced; bytes that are not UTF-8 are kept as they were."""
    try:
        with open(path, "rb") as f:
            text = f.read().decode("utf-8", errors="surrogateescape")
        with open(path, "wb") as f:
            f.write(_redact(text).encode("utf-8", errors="surrogateescape"))
    except OSError as e:
        _say("launch: could not redact %s (%s)" % (path, e.strerror or type(e).__name__), err=True)


class _Parser(argparse.ArgumentParser):
    """argparse whose every message (usage, errors, help) goes through _redact."""

    def _print_message(self, message, file=None):
        if message:
            super()._print_message(_redact(message), file)


# ---------------------------------------------------------------- spec parsing

@dataclass
class Section:
    name: str
    start: int  # index of the <name> line
    end: int    # index of the </name> line


@dataclass
class Spec:
    lines: list
    sections: list = field(default_factory=list)  # head sections in file order, then context
    tail_start: int = 0

    def get(self, name):
        for s in self.sections:
            if s.name == name:
                return s
        return None


def _next_nonblank(lines, i):
    while i < len(lines) and lines[i].strip() == "":
        i += 1
    return i


def parse_spec(lines):
    """Split a review spec (list of lines, no newline chars) into sections; raise SpecError."""
    n = len(lines)
    if _next_nonblank(lines, 0) >= n or lines[_next_nonblank(lines, 0)] != "<task>":
        raise SpecError("the first non-blank line is not <task>")
    sections, seen, pos = [], set(), 0
    while True:
        j = _next_nonblank(lines, pos)
        m = _OPEN_RE.match(lines[j]) if j < n else None
        if not m or m.group(1) not in HEAD_TAGS or m.group(1) in seen:
            break
        name = m.group(1)
        close = next((k for k in range(j + 1, n) if lines[k] == "</%s>" % name), None)
        if close is None:
            raise SpecError("<%s> on line %d has no </%s> line" % (name, j + 1, name))
        sections.append(Section(name, j, close))
        seen.add(name)
        pos = close + 1
    tail_start = next((k for k in range(n - 1, pos - 1, -1) if lines[k] == "<review_scope>"), None)
    if tail_start is None:
        raise SpecError("no <review_scope> line after the head sections")
    ctx_start = next((k for k in range(pos, tail_start) if lines[k] == "<context>"), None)
    if ctx_start is None:
        raise SpecError("no <context> line between the head sections and the tail")
    ctx_end = next((k for k in range(tail_start - 1, ctx_start, -1) if lines[k] == "</context>"), None)
    if ctx_end is None:
        raise SpecError("no </context> line before the tail")
    sections.append(Section("context", ctx_start, ctx_end))
    return Spec(lines, sections, tail_start)


def _read_text_lines(path):
    with open(path, "rb") as f:
        text = f.read().decode("utf-8-sig")
    text = text.replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def _section_block(path, name):
    """The file's lines as one <name> block, wrapped in the tag lines unless it already is one."""
    lines = _read_text_lines(path)
    while lines and lines[0].strip() == "":
        lines.pop(0)
    while lines and lines[-1].strip() == "":
        lines.pop()
    if len(lines) >= 2 and lines[0] == "<%s>" % name and lines[-1] == "</%s>" % name:
        return lines
    return ["<%s>" % name] + lines + ["</%s>" % name]


def _same_path(a, b):
    na = os.path.normcase(os.path.realpath(os.path.abspath(a)))
    nb = os.path.normcase(os.path.realpath(os.path.abspath(b)))
    if na == nb:
        return True
    try:
        return os.path.exists(b) and os.path.samefile(a, b)
    except OSError:
        return False


def _describe(spec):
    parts = ["%s(%d)" % (s.name, s.end - s.start - 1) for s in spec.sections]
    tail_tags = [m.group(1) for m in (_OPEN_RE.match(l) for l in spec.lines[spec.tail_start:]) if m]
    return "sections: %s | tail: %s" % (" ".join(parts), " ".join(tail_tags))


def cmd_build(args):
    if _same_path(args.base, args.out):
        _say("build: refusing to overwrite the base spec %s" % args.base, err=True)
        return 2
    try:
        lines = _read_text_lines(args.base)
        spec = parse_spec(lines)
    except (OSError, UnicodeDecodeError, SpecError) as e:
        _say("build: %s: %s" % (args.base, e), err=True)
        return 2
    lines = list(spec.lines)
    task = spec.get("task")
    for item in args.task_line or []:
        prefix, sep, text = item.partition("=")
        if not sep or not prefix:
            _say("build: --task-line needs PREFIX=TEXT, got %r" % item, err=True)
            return 2
        hit = next((k for k in range(task.start + 1, task.end) if lines[k].startswith(prefix)), None)
        if hit is None:
            _say("build: no line inside <task> starts with %r" % prefix, err=True)
            return 2
        lines[hit] = text
    tails = []
    for item in args.tail_section or []:
        name, sep, path = item.partition("=")
        if not sep or not name or not path:
            _say("build: --tail-section needs NAME=FILE, got %r" % item, err=True)
            return 2
        tails.append((name, path))
    try:
        ctx_block = _section_block(args.context, "context") if args.context else None
        prior_block = _section_block(args.prior, "prior_findings") if args.prior else None
        tail_blocks = [(name, _section_block(path, name)) for name, path in tails]
    except (OSError, UnicodeDecodeError) as e:
        _say("build: %s" % e, err=True)
        return 2
    # tail sections first (they sit after <context>, so every earlier index stays valid), then
    # context (after every head section), then prior
    for name, block in tail_blocks:
        s = next((k for k in range(spec.tail_start, len(lines)) if lines[k] == "<%s>" % name), None)
        e = None if s is None else next((k for k in range(s + 1, len(lines)) if lines[k] == "</%s>" % name), None)
        if e is None:
            _say("build: no <%s> ... </%s> section in the tail (from line %d)"
                 % (name, name, spec.tail_start + 1), err=True)
            return 2
        lines[s:e + 1] = block
    if ctx_block is not None:
        ctx = spec.get("context")
        lines[ctx.start:ctx.end + 1] = ctx_block
    if prior_block is not None:
        prior = spec.get("prior_findings")
        if prior is not None:
            lines[prior.start:prior.end + 1] = prior_block
        else:
            after = max(s.end for s in spec.sections if s.name in ("task", "build_spec"))
            lines[after + 1:after + 1] = prior_block
    try:
        new_spec = parse_spec(lines)
    except SpecError as e:
        _say("build: the new spec does not parse: %s" % e, err=True)
        return 2
    data = _redact("\n".join(lines) + "\n").encode("utf-8")
    out_dir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    with open(args.out, "wb") as f:
        f.write(data)
    _say(_describe(new_spec))
    _say("size: %d bytes, %d lines -> %s" % (len(data), len(lines), args.out))
    return 0


# ---------------------------------------------------------------- diff

def _file_lines(path):
    with open(path, "rb") as f:
        text = f.read().decode("utf-8", errors="replace")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [l.rstrip("\r") for l in lines]


def _snapshot_path(snapdir, rel, layout):
    """(path, "tree" | "flat") of the snapshot copy of rel, or (None, None)."""
    parts = rel.split("/")
    candidates = []
    if layout in (None, "tree"):
        candidates.append((os.path.join(snapdir, *parts), "tree"))
    if layout in (None, "flat"):
        candidates.append((os.path.join(snapdir, parts[-1]), "flat"))
    return next((c for c in candidates if os.path.isfile(c[0])), (None, None))


def _snapshot_items(cmd, args, layout):
    """[(rel, target, snapshot path | None, "tree" | "flat" | None, target exists)] for args.files, or
    None after an error line: a file on neither side, or an ambiguous snapshot match."""
    items = []
    for raw in args.files:
        rel = raw.replace("\\", "/")
        while rel.startswith("./"):
            rel = rel[2:]
        target = os.path.join(args.root, *rel.split("/"))
        snap, how = _snapshot_path(args.snapshot, rel, layout)
        have_target = os.path.isfile(target)
        if snap is None and not have_target:
            _say("%s: %s is in neither the snapshot nor ROOT" % (cmd, rel), err=True)
            return None
        items.append((rel, target, snap, how, have_target))
    # a snapshot file stands for one listed path only, and a flat match must be unambiguous
    by_snap, by_base = {}, {}
    for rel, _, snap, _, _ in items:
        if snap is not None:
            by_snap.setdefault(os.path.normcase(os.path.abspath(snap)), []).append(rel)
        by_base.setdefault(os.path.normcase(rel.split("/")[-1]), []).append(rel)
    clashes = [rels for rels in by_snap.values() if len(rels) > 1]
    for rel, _, _, how, _ in items:
        group = by_base[os.path.normcase(rel.split("/")[-1])]
        if how == "flat" and len(group) > 1 and group not in clashes:
            clashes.append(group)
    if clashes:
        for group in clashes:
            _say("%s: ambiguous snapshot match for %s (one snapshot file or a shared flat basename) - "
                 "snapshot them as a tree (DIR/<relpath>)" % (cmd, ", ".join(group)), err=True)
        return None
    return items


def cmd_diff(args):
    items = _snapshot_items("diff", args, args.snapshot_layout)
    if items is None:
        return 2
    out_lines, changed = [], 0
    for rel, target, snap, how, have_target in items:
        if how == "flat":
            _say("diff: %s <- snapshot/%s (flat)" % (rel, rel.split("/")[-1]))
        if snap is None:
            body = _file_lines(target)
            out_lines.append("=== NEW FILE %s ===" % rel)
            out_lines.extend(body)
            changed += len(body)
            continue
        a = _file_lines(snap)
        b = _file_lines(target) if have_target else []  # missing under ROOT: diff against empty
        d = list(difflib.unified_diff(a, b, fromfile="a/" + rel, tofile="b/" + rel, n=3, lineterm=""))
        out_lines.extend(d)
        changed += sum(1 for l in d[2:] if l[:1] in ("+", "-"))
    data = ("\n".join(out_lines) + "\n") if out_lines else ""
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "wb") as f:
        f.write(_redact(data).encode("utf-8"))
    _say("diff: %d files, changed lines: %d -> %s" % (len(args.files), changed, args.out))
    return 0


# ---------------------------------------------------------------- growth

TEST_DIRS = {"tests", "test", "__tests__", "e2e", "__snapshots__", "__mocks__", "fixtures", "testdata"}
TEST_NAMES = ("test_*.*", "*_test.*", "*.test.*", "*.spec.*", "conftest.py", "*.snap")
LOCKFILES = {"package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb",
             "uv.lock", "poetry.lock", "Pipfile.lock", "Cargo.lock", "go.sum", "composer.lock", "Gemfile.lock"}
# inherited variables that would point git at another repo, index or object store than ROOT's
GIT_REDIRECTS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                 "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_PREFIX")
_GROWTH_RE = re.compile(r"growth base=(\S+) loc=([0-9]+)\+[0-9]+ removed=[0-9]+ files=[0-9]+"
                        r"(?: round1=([0-9]+) grew=[+-][0-9]+ \((?:-?[0-9]+%|new)\) (?:continue|STOP))?")


def _growth_kind(path):
    """"prod", "test", or None for a path that is not counted."""
    *dirs, name = path.split("/")
    if ".fabstra" in dirs or name in LOCKFILES:
        return None
    if TEST_DIRS.intersection(dirs) or any(fnmatch.fnmatchcase(name, p) for p in TEST_NAMES):
        return "test"
    return "prod"


def _git_out(cwd, *argv, env=None):
    """stdout of one git call in cwd; SpecError with git's own message when it fails."""
    if env is None:
        env = {k: v for k, v in os.environ.items() if k not in GIT_REDIRECTS}
    r = _run(["git", "-C", cwd, *argv], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
             stderr=subprocess.PIPE, env=env)
    if r.returncode != 0:
        why = r.stderr.decode("utf-8", errors="replace").strip() or "no message"
        raise SpecError("git %s failed (exit %d): %s" % (" ".join(argv), r.returncode, why))
    return r.stdout.decode("utf-8", errors="replace")


def _growth_limits(top, sha, paths):
    """The PATH arguments as clean top-level-relative paths; one that exists nowhere is an error."""
    limits = []
    for raw in paths:
        rel = posixpath.normpath(raw.replace("\\", "/"))
        if os.path.isabs(rel) or rel.split("/")[0] == "..":
            raise SpecError("PATH %s is not relative to the top level %s" % (raw, top))
        if not os.path.lexists(os.path.join(top, rel)) and not _git_out(
                top, "--literal-pathspecs", "ls-tree", "--name-only", sha, "--", rel):
            raise SpecError("PATH %s is neither under %s nor in the base commit" % (raw, top))
        limits.append(rel)
    return limits


def _git_counts(args):
    """(12-char base, [(path, added, removed)]) of the work tree, untracked files included, against
    --base. Staging happens in a throwaway index and object store; the repo itself is only read."""
    top = _git_out(args.root, "rev-parse", "--show-toplevel").rstrip("\r\n")
    sha = _git_out(top, "rev-parse", "--verify", "--end-of-options", args.base + "^{commit}").strip()
    if not re.fullmatch(r"[0-9a-f]{40,64}", sha):
        raise SpecError("--base %r does not name one commit" % args.base)
    limits = [os.path.normcase(p) for p in _growth_limits(top, sha, args.files)]
    index, objects = (os.path.join(top, _git_out(top, "rev-parse", "--git-path", p).rstrip("\r\n"))
                      for p in ("index", "objects"))
    with tempfile.TemporaryDirectory(prefix="fabstra-growth-") as tmp:
        env = {k: v for k, v in os.environ.items() if k not in GIT_REDIRECTS}
        env.update(GIT_INDEX_FILE=os.path.join(tmp, "index"), GIT_OBJECT_DIRECTORY=os.path.join(tmp, "objects"),
                   GIT_ALTERNATE_OBJECT_DIRECTORIES=os.path.abspath(objects))
        os.mkdir(env["GIT_OBJECT_DIRECTORY"])
        if os.path.exists(index):
            shutil.copy2(index, env["GIT_INDEX_FILE"])  # with its mtime: git's racy-clean check reads it
        # no daemon, shared index file or hook may write into the real .git
        _git_out(top, "-c", "core.fsmonitor=false", "-c", "core.splitIndex=false", "-c", "core.safecrlf=false",
                 "-c", "core.hooksPath=" + tmp, "add", "-A", env=env)
        raw = _git_out(top, "diff", "--cached", "--numstat", "-z", "-M", "--ignore-cr-at-eol", "--no-ext-diff",
                       "--no-textconv", sha, env=env)
    counts, fields = [], iter(raw.split("\0")[:-1])
    for entry in fields:
        added, removed, path = entry.split("\t", 2)
        if not path:  # a rename: the old and the new path follow as fields of their own
            next(fields)
            path = next(fields)
        key = os.path.normcase(path)
        if added != "-" and (not limits or any(p == "." or key == p or key.startswith(p + os.sep) for p in limits)):
            counts.append((path, int(added), int(removed)))
    return sha[:12], counts


def _is_binary(path):
    with open(path, "rb") as f:
        return b"\0" in f.read(8000)  # git's own test


def _snapshot_counts(args):
    """[(path, added, removed)] of the changed listed files, or None after an error line."""
    if not args.files:
        raise SpecError("--snapshot needs at least one FILE")
    for d in (args.snapshot, args.root):
        if not os.path.isdir(d):
            raise SpecError("%s is not a folder" % d)
    items = _snapshot_items("growth", args, None)
    if items is None:
        return None
    counts = {}
    for rel, target, snap, how, have_target in items:
        if how == "flat":
            _say("growth: %s <- snapshot/%s (flat)" % (rel, rel.split("/")[-1]), err=True)
        sides = [snap, target if have_target else None]
        if any(p and _is_binary(p) for p in sides):
            continue
        a, b = (_file_lines(p) if p else [] for p in sides)
        # autojunk off: it drops a file's repeated lines, which then count as rewritten
        ops = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
        if ops or None in sides:
            counts[rel] = (rel, sum(o[4] - o[3] for o in ops), sum(o[2] - o[1] for o in ops))
    return list(counts.values())


def cmd_growth(args):
    try:
        prev = None
        if args.round1 is not None:
            prev = _GROWTH_RE.fullmatch(args.round1.strip())
            if prev is None:
                raise SpecError("--round1 is not a growth line: %r" % args.round1)
        base, counts = _git_counts(args) if args.base is not None else ("snapshot", _snapshot_counts(args))
        if counts is None:
            return 2
        if prev and prev[1] != base:
            raise SpecError("the two counts start from different points: --round1 has base=%s, this run base=%s"
                            % (prev[1], base))
    except (SpecError, OSError, ValueError) as e:
        _say("growth: %s" % e, err=True)
        return 2
    prod = [c for c in counts if _growth_kind(c[0]) == "prod"]
    test = [c for c in counts if _growth_kind(c[0]) == "test"]
    loc = sum(c[1] for c in prod)
    line = "growth base=%s loc=%d+%d removed=%d files=%d" % (
        base, loc, sum(c[1] for c in test), sum(c[2] for c in prod), len(prod) + len(test))
    if not prev:
        _say(line)
        return 0
    round1 = int(prev[3] or prev[2])
    grew = loc - round1
    stop = grew > 100 and grew * 2 > round1
    pct = "%d%%" % int(grew * 100 / round1) if round1 else "new"
    _say("%s round1=%d grew=%+d (%s) %s" % (line, round1, grew, pct, "STOP" if stop else "continue"))
    if not stop:
        return 0
    for path, added, _ in sorted(prod, key=lambda c: (-c[1], c[0]))[:5]:
        if added:  # escaped: a name the console cannot encode must not turn the STOP into a crash
            _say("  +%d %s" % (added, path.encode("ascii", "backslashreplace").decode("ascii")))
    return 3


# ---------------------------------------------------------------- quota

def proxy_key():
    """Same source as ~/bin/proxy-key: $MODEL_ROUTER_KEY, else the first api-keys entry of
    ${CLIPROXY_DIR:-~/cli-proxy-api}/config.yaml. Raises SpecError without the key value."""
    k = os.environ.get("MODEL_ROUTER_KEY")
    if k:
        return k
    cfg = os.path.join(os.environ.get("CLIPROXY_DIR") or os.path.join(os.path.expanduser("~"), "cli-proxy-api"),
                       "config.yaml")
    try:
        with open(cfg, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        raise SpecError("proxy key: %s not found - set CLIPROXY_DIR or MODEL_ROUTER_KEY" % cfg)
    m = re.search(r'api-keys:\s*\n\s*-\s*"?([^"\n]+)"?', text)
    if not m:
        raise SpecError("proxy key: no api-keys entry in %s" % cfg)
    return m.group(1).strip()


# Native-home quota (2026-12-03, 8317 retired): which Codex homes count, what a probe says.
HOME_ROOT = os.path.expanduser("~")
FAST_PIN = os.path.join(HOME_ROOT, ".codex-fast-pin")
ALWAYS_HOMES = ("pro", "codex", "biz")  # after the fast-pin homes; "codex" is ~/.codex (T3 codex)
PROBE_PROMPT = "Reply with exactly: PROBE-OK"
PROBE_OK = "PROBE-OK"
USAGE_URL = "https://chatgpt.com/backend-api/codex/usage"
_PHT = timezone(timedelta(hours=8))
# Account-quota evidence (positive-only): ONLY the terminal error line of a failed codex exec run (the
# last non-empty stderr line; the last non-empty stdout line when stderr is empty), in one of two forms:
#   - text: optional "ERROR:"/"error:", then "You've hit your usage limit" ("You have"; ' or U+2019)
#     with a word boundary after "limit" ("usage limiter" is not it) - QUOTA_PATTERNS;
#   - JSON: the line IS a JSON object, or ends in one after a prefix (the first "{" that decodes
#     starts it and nothing but whitespace follows it), whose error.type, error.code, top-level
#     type or top-level code equals usage_limit_reached or rate_limit_reached - QUOTA_CODES. A quota
#     code in any other field, or a line that is not parseable that way, is not this form.
# Anything else - "usage limit" in another phrasing, quota text on an earlier line, a bare 429,
# "Too Many Requests" or "rate limit" - is NOT quota. Only the class is printed, never the text.
QUOTA_PATTERNS = (
    re.compile(r"^(?:ERROR:|error:)?\s*You(?:'|’| ha)ve hit your usage limit\b"),
)
QUOTA_CODES = ("usage_limit_reached", "rate_limit_reached")


def _terminal_json(line):
    """The JSON object the line is, or the {...} object that ends it after a prefix; else None.
    The first "{" that decodes as JSON starts it; text after it (other than whitespace), or a
    decoded value that is not an object, means the line has no such object."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", line):
        try:
            obj, end = dec.raw_decode(line, m.start())
        except ValueError:
            continue
        return obj if isinstance(obj, dict) and not line[end:].strip() else None
    return None


def _is_quota_line(line):
    """True when the terminal error line is in one of the two account-quota forms above."""
    if any(p.search(line) for p in QUOTA_PATTERNS):
        return True
    obj = _terminal_json(line)
    if obj is None:
        return False
    vals = [obj.get("type"), obj.get("code")]
    err = obj.get("error")
    if isinstance(err, dict):
        vals += [err.get("type"), err.get("code")]
    return any(isinstance(v, str) and v in QUOTA_CODES for v in vals)


def _home_dir(name):
    return os.path.join(HOME_ROOT, ".codex" if name == "codex" else ".codex-" + name)


def _split_pin_homes(value):
    """The homes= value as ~/bin/codex-fast-home reads it (`tr -s ',[:space:]' ' '`): names
    separated by commas and/or whitespace, empty parts dropped."""
    return [n for n in re.split(r"[,\s]+", value) if n]


def _pin_until(text):
    """The until= value as ~/bin/codex-fast-home reads it (`sed -n 's/^until=//p' | tr -d '[:space:]'`):
    every line that starts with until=, values joined, all whitespace removed; "" when absent."""
    return re.sub(r"\s", "", "".join(ln[len("until="):] for ln in text.splitlines() if ln.startswith("until=")))


def _pin_homes_value(text):
    """The homes= value as ~/bin/codex-fast-home reads it (`sed -n 's/^homes=//p'`): every line that
    starts with homes=, values joined by a newline (split later on commas and whitespace); "" when absent."""
    return "\n".join(ln[len("homes="):] for ln in text.splitlines() if ln.startswith("homes="))


def _pin_homes(today=None):
    """Names from ~/.codex-fast-pin homes= while its until= date (PHT) has not passed; else []."""
    try:
        with open(FAST_PIN, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    until = _pin_until(text)
    homes = _split_pin_homes(_pin_homes_value(text))
    if not until or not homes:
        return []
    today = today or datetime.now(_PHT).date().isoformat()
    if today > until:
        return []
    return homes


def eligible_homes():
    """[(name, dir)]: fast-pin homes, then pro, codex, biz - de-duplicated, only those with auth.json."""
    out, seen = [], set()
    for name in _pin_homes() + list(ALWAYS_HOMES):
        d = _home_dir(name)
        if d in seen:
            continue
        seen.add(d)
        if os.path.isfile(os.path.join(d, "auth.json")):
            out.append((name, d))
    return out


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect: urllib raises HTTPError with the 3xx code, so the bearer and account
    headers never travel to a redirect destination."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_USAGE_OPENER = urllib.request.build_opener(_NoRedirect)


def _usage_status(home):
    """HTTP status of the home's /codex/usage call, or None (no login file, offline, no answer, or a
    redirect - refused, never followed, never revocation evidence). The token goes only to
    chatgpt.com and is never printed."""
    try:
        with open(os.path.join(home, "auth.json"), encoding="utf-8") as f:
            t = json.load(f)["tokens"]
    except Exception:
        return None
    req = urllib.request.Request(USAGE_URL, headers={
        "Authorization": "Bearer %s" % t.get("access_token", ""), "chatgpt-account-id": t.get("account_id", ""),
        "User-Agent": "codex_cli_rs/0.167.0"})
    try:
        with _USAGE_OPENER.open(req, timeout=8) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return None if 300 <= e.code < 400 else e.code
    except Exception:
        return None


def _codex_exec(argv, env, timeout):
    """Run one codex probe through the _popen seam, no shell, cwd = a fresh empty temp dir (codex
    echoes its workdir, so a path can never feed the quota matcher); (stdout, stderr, returncode),
    or None on timeout or start failure. Output goes to temp files, not pipes, so a killed tree
    cannot leave a read hanging. Any exit from the wait other than the child's own end (timeout,
    Ctrl-C, any exception) kills the whole tree."""
    with tempfile.TemporaryDirectory(prefix="frr-probe-", ignore_cleanup_errors=True) as cwd, \
            tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            proc = _popen(argv, stdin=subprocess.DEVNULL, stdout=out, stderr=err, env=env, cwd=cwd,
                          start_new_session=not _IS_WINDOWS)
        except OSError:
            return None
        settled = False
        try:
            try:
                rc = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                return None  # the finally kills the tree
            settled = True
        finally:
            if not settled:
                _kill_tree(proc)
        out.seek(0)
        err.seek(0)
        return (out.read().decode("utf-8", errors="replace"), err.read().decode("utf-8", errors="replace"), rc)


def _classify_probe(result):
    """"ok" | "quota" | "unknown" from a _codex_exec result (stdout, stderr, returncode).
    ok = exit 0 AND a stdout line that is exactly PROBE-OK after strip (an echoed prompt never is);
    exit 0 without it -> unknown. quota = non-zero exit AND the terminal error line (the last
    non-empty stderr line, else the last non-empty stdout line) is a quota form (_is_quota_line); any other
    non-zero exit (a transport or stream failure, quota text on an earlier line) -> unknown."""
    if result is None:
        return "unknown"
    stdout, stderr, rc = result
    if rc == 0:
        return "ok" if any(line.strip() == PROBE_OK for line in stdout.splitlines()) else "unknown"
    lines = [ln.strip() for ln in stderr.splitlines() if ln.strip()] or \
        [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    if lines and _is_quota_line(lines[-1]):
        return "quota"
    return "unknown"


def _probe(home, model, timeout):
    exe = shutil.which("codex") or "codex"
    env = dict(os.environ, CODEX_HOME=home, CODEX_DIRECT="1")
    env.pop("CODEX_ROUTER", None)  # a native probe never rides the router (~/bin/codex opt-in)
    argv = [exe, "exec", "--skip-git-repo-check", "-s", "read-only", "-m", model,
            "-c", "model_reasoning_effort=low", PROBE_PROMPT]
    try:
        return _classify_probe(_codex_exec(argv, env, timeout))
    except Exception:  # never let output (or a token) reach the console
        return "unknown"


def _live_homes(quiet=False):
    """eligible_homes() minus the homes whose /usage answers 401 (revoked; reported unless quiet)."""
    homes = []
    for name, d in eligible_homes():
        if _usage_status(d) == 401:
            if not quiet:
                _say("%s revoked (usage 401) - excluded" % name)
            continue
        homes.append((name, d))
    return homes


def run_quota(port, models, retry_wait=60, timeout=120):
    """Native Codex homes (port is ignored, kept for callers). Exit 0 only when two rounds,
    retry_wait seconds apart, give a quota form for every eligible home x model; 1 as soon as any
    probe answers PROBE-OK; 2 on any unknown result, when no home is eligible, or when the eligible
    set (re-read before round two and again before returning 0) is not the one round one probed.
    /usage is used only to drop revoked (401) homes - never as availability evidence (bcost.py,
    6.2 models)."""
    if retry_wait < 0:
        _say("quota: --retry-wait must be >= 0", err=True)
        return 2
    homes = _live_homes()
    if not homes:
        _say("quota: no eligible Codex home (none with a live auth.json)", err=True)
        return 2
    for probe in (1, 2):
        kinds = []
        for name, d in homes:
            for model in models:
                kind = _probe(d, model, timeout)
                _say("%s %s %s" % (name, model, kind))
                if kind == "ok":
                    return 1
                kinds.append(kind)
        if not kinds or any(k != "quota" for k in kinds):
            return 2
        if probe == 1:
            _say("quota: every home x model answered a quota form; probing again in %d s "
                 "(transient cooldown check)" % retry_wait)
            _sleep(retry_wait)
        if _live_homes(quiet=True) != homes:
            _say("quota: the eligible home set changed %s - not confirmed, rerun quota"
                 % ("during the retry wait" if probe == 1 else "during the second round"), err=True)
            return 2
    return 0


def cmd_quota(args):
    return run_quota(args.port, args.models, args.retry_wait, args.probe_timeout)


# ---------------------------------------------------------------- extract

_TOP_RE = re.compile(r"(?m)^[\[{]")  # a top-level value starts at column 0, never indented


def _cut_short(text, start, err):
    """True when the value at start is JSON cut short - decoding ran past the end of its first line,
    or stopped inside a string or a true/false/null literal - not a text line that starts with a
    bracket (such as the "[claude-code:unrecognized_model] {...}" warning)."""
    eol = text.find("\n", start)
    eol = len(text) if eol < 0 else eol
    if eol > start and text[eol - 1] == "\r":
        eol -= 1
    if err.pos >= eol or err.msg.startswith("Unterminated string"):
        return True
    rest = text[err.pos:eol].strip()
    return bool(rest) and any(lit.startswith(rest) for lit in ("true", "false", "null"))


def find_result(text):
    """(result, bad): result is the last top-level JSON object with "duration_ms" or "type":
    "result", or None; bad is the offset of a top-level value cut short, or None.
    A top-level value starts at column 0, or right after another top-level value on its line; each
    is decoded and skipped whole, so nothing nested in one is ever a candidate. A value cut short
    ends the scan (bad is set); a column-0 bracket that is not JSON at all is a text line."""
    dec = json.JSONDecoder()
    found, pos = None, 0
    while True:
        m = _TOP_RE.search(text, pos)
        if m is None:
            return found, None
        start = m.start()
        while True:
            try:
                obj, end = dec.raw_decode(text, start)
            except json.JSONDecodeError as e:
                if _cut_short(text, start, e):
                    return found, start
                pos = start + 1
                break
            if isinstance(obj, dict) and ("duration_ms" in obj or obj.get("type") == "result"):
                found = obj
            pos = end
            nxt = end
            while nxt < len(text) and text[nxt] in " \t":
                nxt += 1
            if nxt < len(text) and text[nxt] in "[{":
                start = nxt  # another value on the same line: decoded (and skipped) whole too
                continue
            break


def default_findings(out_path, family="sol"):
    p = out_path[:-4] if out_path.endswith(".out") else out_path
    if p.endswith(".md"):
        p = p[:-3]
    return p + "-findings-%s.md" % family


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def run_extract(out_path, findings=None, effort=None):
    try:
        with open(out_path, "rb") as f:
            text = f.read().decode("utf-8", errors="replace")
    except OSError as e:
        _say("extract: cannot read %s: %s" % (out_path, e.strerror))
        return 4
    obj, bad = find_result(text)
    if bad is not None:
        _say("extract: trailing undecodable JSON at line %d in %s" % (text.count("\n", 0, bad) + 1, out_path))
        return 4
    if obj is None:
        _say("extract: no result JSON in %s" % out_path)
        return 4
    if obj.get("is_error") is True:
        _say("extract: is_error true (subtype=%s, api_error_status=%s)"
             % (obj.get("subtype"), obj.get("api_error_status")))
        return 4
    if obj.get("subtype") != "success":
        _say("extract: subtype %s, not success" % obj.get("subtype"))
        return 4
    result = obj.get("result")
    if not isinstance(result, str) or not result.strip():
        _say("extract: empty result")
        return 4
    dest = findings or default_findings(out_path)
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    with open(dest, "w", encoding="utf-8", newline="") as f:
        f.write(_redact(result))
    usage = obj.get("usage") if isinstance(obj.get("usage"), dict) else {}
    model = "+".join(obj.get("modelUsage") or {}) or "?"
    ms = _num(obj.get("duration_ms"))
    secs = int(ms + 500) // 1000 if ms is not None else "?"
    cost = _num(obj.get("total_cost_usd"))

    def tok(k):
        v = _num(usage.get(k))
        return v if v is not None else "?"

    _say("api-seat model=%s effort=%s s=%s in=%s out=%s cache=%s (Claude Code estimate (Opus rates) $%s)"
         % (model, effort or "?", secs, tok("input_tokens"), tok("output_tokens"),
            tok("cache_read_input_tokens"), ("%.2f" % cost) if cost is not None else "?"))
    return 0


def cmd_extract(args):
    return run_extract(args.out, args.findings)


# ---------------------------------------------------------------- launch

def _kill_tree(proc):
    """Kill proc and every descendant (Windows: taskkill /T /F; POSIX: its process group), then wait."""
    killed = False
    if _IS_WINDOWS:
        try:
            r = _run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            killed = r.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            pass
    elif _killpg is not None:
        try:
            _killpg(proc.pid, _SIGKILL)
            killed = True
        except OSError:
            pass
    if not killed and proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=10)  # bounded: a process that survives the kill never hangs the caller
    except subprocess.TimeoutExpired:
        pass


def cmd_launch(args):
    if not (getattr(args, "jc_go", "") or "").strip():
        _say("launch: no --jc-go - the API seat runs only on JC's go naming it in this run "
             "(transport.md, API seat); not launched", err=True)
        return 2
    spec = args.spec
    if not os.path.isfile(spec):
        _say("launch: %s not found" % spec, err=True)
        return 2
    if not args.skip_quota:
        if not args.native_checked:
            _say("launch: --native-checked missing - the lead checks the fast native homes first "
                 "(codex-fast-home exit 3 = spent, transport.md API seat), or pass --skip-quota", err=True)
            return 2
        rc = run_quota(DEFAULT_PORT, DEFAULT_MODELS)
        if rc != 0:
            _say("launch: quota exit %d - the API seat is not confirmed; not launched" % rc, err=True)
            return rc
    try:
        key = proxy_key()
    except (SpecError, ValueError) as e:
        _say("launch: %s" % e, err=True)
        return 2
    _add_secret(key)
    # one port: the starter is pinned to the port claude uses, whatever this shell inherited
    starter_env = dict(os.environ)
    inherited = (starter_env.get("OPENAI_API_PROXY_PORT") or "").strip()
    if inherited and inherited != str(API_PORT):
        _say("launch: OPENAI_API_PROXY_PORT=%s in the environment is ignored - the API seat is %d"
             % (inherited, API_PORT))
    starter_env["OPENAI_API_PROXY_PORT"] = str(API_PORT)
    # captured, not inherited, so every line goes through _say; the starter's Start-Process child
    # does not inherit the pipes, so communicate() returns once the starter exits
    try:
        r = _run(["powershell", "-NoProfile", "-File", START_API_PROXY], stdout=subprocess.PIPE,
                 stderr=subprocess.PIPE, env=starter_env, timeout=300)
        prc = r.returncode
        _say_lines(r.stdout)
        _say_lines(r.stderr, err=True)
    except subprocess.TimeoutExpired as e:
        _say_lines(e.stdout)
        _say_lines(e.stderr, err=True)
        prc = "%s" % type(e).__name__
    except OSError as e:
        prc = "%s" % type(e).__name__
    if prc != 0:
        _say("launch: start-api-proxy.ps1 failed (%s) - the API seat failed" % prc)
        return 3
    env = dict(os.environ)
    env.update({
        "CLAUDE_CODE_MAX_CONTEXT_TOKENS": API_CONTEXT[args.model],  # overwrites an inherited value
        "ANTHROPIC_BASE_URL": "http://127.0.0.1:%d" % API_PORT,
        "ANTHROPIC_AUTH_TOKEN": key,
    })
    argv = ["claude", "-p", "--model", "%s-%s" % (args.model, args.effort), "--effort", args.effort, "--bare",
            "--max-turns", str(args.max_turns), "--permission-mode", "default",
            "--allowedTools", "Read,Grep,Glob,Bash", "--output-format", "json"]
    out = spec + ".out"
    extra = {} if _IS_WINDOWS else {"start_new_session": True}  # POSIX: own group, killed whole
    status = 130
    try:
        with open(spec, "rb") as fin, open(out, "wb") as fout:
            try:
                proc = _popen(argv, stdin=fin, stdout=fout, stderr=subprocess.STDOUT, env=env, **extra)
            except OSError as e:
                _say("launch: claude did not start (%s)" % type(e).__name__)
                return 2
            try:
                status = _wait_claude(proc, args.timeout)
            except KeyboardInterrupt:
                status = 130
    finally:
        _redact_file(out)  # every outcome: the raw output never keeps a key
    if status == 130:
        return 130
    family = "astra" if "astra" in args.model else "sol"
    rc = run_extract(out, default_findings(out, family), effort=args.effort)
    return rc if rc != 0 else status


def _wait_claude(proc, timeout):
    """0 when claude exited 0, 5 on a non-zero exit, 6 on the wall timeout (tree killed). Any
    exception during the wait - Ctrl-C included - kills the process tree first, then propagates."""
    settled = False
    try:
        try:
            rc = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            settled = True
            _say("launch: timeout after %d s (process tree killed)" % timeout)
            return 6
        settled = True
        if rc != 0:
            _say("launch: claude exit %d" % rc)
            return 5
        return 0
    finally:
        if not settled:
            _kill_tree(proc)
            _say("launch: interrupted (process tree killed)")


# ---------------------------------------------------------------- main

def main(argv=None):
    _load_secrets()  # before parsing, so argparse's own messages are redacted too
    ap = _Parser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="next round's review spec from the previous one")
    b.add_argument("--base", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--task-line", action="append", metavar="PREFIX=TEXT")
    b.add_argument("--prior")
    b.add_argument("--context")
    b.add_argument("--tail-section", action="append", metavar="NAME=FILE")
    b.set_defaults(func=cmd_build)

    d = sub.add_parser("diff", help="unified diff of snapshot vs root for the given files")
    d.add_argument("--snapshot", required=True)
    d.add_argument("--root", required=True)
    d.add_argument("--out", required=True)
    d.add_argument("--snapshot-layout", choices=("flat", "tree"))
    d.add_argument("files", nargs="+")
    d.set_defaults(func=cmd_diff)

    g = sub.add_parser("growth", help="lines added since the build start; STOP when fix rounds grew too much")
    g.add_argument("--root", required=True)
    start = g.add_mutually_exclusive_group(required=True)
    start.add_argument("--base", metavar="COMMIT", help="git: the commit the build started from")
    start.add_argument("--snapshot", metavar="DIR", help="non-git: copies of the files from the build start")
    g.add_argument("--round1", metavar="LINE", help="an earlier growth line, pasted whole")
    g.add_argument("files", nargs="*", metavar="PATH",
                   help="git: limit the count to these files or folders; --snapshot: the files to count")
    g.set_defaults(func=cmd_growth)

    q = sub.add_parser("quota", help="confirm the subscription seats are out of quota")
    q.add_argument("--port", type=int, default=DEFAULT_PORT,
                   help="accepted but ignored: quota probes the native Codex homes, not the proxy")
    q.add_argument("--models", nargs="+", default=list(DEFAULT_MODELS),
                   help="models to probe (default: %s, the pair FabStra runs and the pair launch "
                        "always probes; any id is accepted here as an explicit diagnostic input)"
                        % " ".join(DEFAULT_MODELS))
    q.add_argument("--retry-wait", type=int, default=60, metavar="SECONDS")
    q.add_argument("--probe-timeout", type=int, default=120, metavar="SECONDS",
                   help="wall timeout of one codex exec probe (default 120)")
    q.set_defaults(func=cmd_quota)

    la = sub.add_parser(
        "launch", help="quota, start 8319, claude -p on the API seat, extract",
        description="quota, start 8319, claude -p --model <model>-<effort> --effort <effort> on the API seat, "
                    "extract. 8319 serves only effort-suffixed ids (each pinned to its reasoning effort by a "
                    "payload rule) because the proxy otherwise drops the effort and OpenAI runs its default. "
                    "8319 also still serves the deprecated plain gpt-6.1-sol with no effort rule (OpenAI "
                    "default effort) for older launch lines; launch never sends it.")
    la.add_argument("--spec", required=True)
    la.add_argument("--jc-go", default="",
                    help="JC's go naming the API seat in this run, quoted; launch refuses without it")
    la.add_argument("--model", choices=API_MODELS, default="gpt-6.3-astra",
                    help="upstream model (default gpt-6.3-astra); context 272000; findings -findings-astra.md")
    la.add_argument("--effort", choices=API_EFFORTS, default="xhigh",
                    help="reasoning effort, sent as the id suffix <model>-<effort> (default xhigh)")
    la.add_argument("--timeout", type=int, default=1800)
    la.add_argument("--max-turns", type=int, default=30)
    la.add_argument("--skip-quota", action="store_true")
    la.add_argument("--native-checked", action="store_true",
                    help="the lead ran codex-fast-home (exit 3); required unless --skip-quota")
    la.set_defaults(func=cmd_launch)

    e = sub.add_parser("extract", help="report + api-seat line from a launch's .out file")
    e.add_argument("--out", required=True)
    e.add_argument("--findings")
    e.set_defaults(func=cmd_extract)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
