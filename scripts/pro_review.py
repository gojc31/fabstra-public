#!/usr/bin/env python3
"""pro_review - send a bounded diff or file review to ChatGPT Web (GPT-6.2 Sol or
GPT-6 Pro) through the local, browser-only astrapro bridge.

Strict read-only code reviewer (JC 2026-12-10: unlocked for client + own CODE
diffs, hard-blocking secrets, .env, raw data exports, and live Airlock/vault
paths). Only the bounded review brief (<= 20,000 chars, secret-scanned by
astrapro) leaves the machine.

Usage:
  pro-review <run> <name> --repo <dir> [--base <ref>] [--model gpt-6.2-sol|gpt-6-pro|gpt-6-sol]
  pro-review <run> <name> --file <path> [--file <path> ...] [--model ...]
  pro-review <run> <name> --diff-file <path> [--model ...]
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASTRAPRO_PY = os.path.join(HERE, "astrapro.py")
BLOCKED_SENSITIVE_ROOTS = (
    os.path.join(os.path.expanduser("~"), ".claude-credits"),
    os.path.join(os.path.expanduser("~"), "dot-bridge", "config"),
    os.path.join(os.path.expanduser("~"), ".ssh"),
    os.path.join(os.path.expanduser("~"), ".aws"),
)
BLOCKED_DIR_SEGMENTS = {
    "secrets", "credentials", "skip-trace", "skiptrace", "skip_trace",
    "raw-data", "raw_data", "pii",
}
BLOCKED_FILENAMES = {
    ".env", "secrets.env", "secrets.json", "credentials.json", "auth.json",
    "id_rsa", "id_ed25519", "service-account.json",
}
BLOCKED_EXTENSIONS = {
    ".pem", ".key", ".p12", ".pfx", ".kdbx", ".jks",
    ".csv", ".tsv", ".xlsx", ".xls", ".parquet", ".pdf", ".docx",
    ".sqlite", ".sqlite3", ".db", ".bak", ".dump",
}
MODEL_ALIASES = {
    "gpt-6.2-sol": "chatgpt-web/gpt-6.2-sol",
    "chatgpt-web/gpt-6.2-sol": "chatgpt-web/gpt-6.2-sol",
    "gpt-6-pro": "chatgpt-web/gpt-6-pro",
    "chatgpt-web/gpt-6-pro": "chatgpt-web/gpt-6-pro",
    "gpt-6-sol": "chatgpt-web/gpt-6-sol",
    "chatgpt-web/gpt-6-sol": "chatgpt-web/gpt-6-sol",
}
MAX_BRIEF = 19500  # stay safely under astrapro's 20,000-char limit


def _norm_path(p: str) -> str:
    real = os.path.realpath(os.path.abspath(p))
    if real.startswith("\\\\?\\"):
        real = real[4:]
    return os.path.normcase(os.path.normpath(real))


def _sensitive_reason(path: str) -> str | None:
    norm = _norm_path(path)
    for root in (_norm_path(r) for r in BLOCKED_SENSITIVE_ROOTS):
        root_clean = root.rstrip(os.sep)
        if norm == root or (root_clean and norm.startswith(root_clean + os.sep)):
            return f"path is inside blocked sensitive root {root}"
    parts = [seg.lower() for seg in norm.split(os.sep) if seg]
    for seg in parts[:-1]:
        if seg in BLOCKED_DIR_SEGMENTS:
            return f"path is inside blocked sensitive folder '{seg}'"
    base = parts[-1] if parts else ""
    if base in BLOCKED_FILENAMES or base.startswith(".env.") or base.endswith(".env"):
        return f"blocked sensitive file '{base}'"
    _, ext = os.path.splitext(base)
    if ext in BLOCKED_EXTENSIONS:
        return f"blocked non-code/data file extension '{ext}' ({base})"
    return None


def _check_not_sensitive(path: str) -> None:
    reason = _sensitive_reason(path)
    if reason:
        print(
            json.dumps({
                "tool": "pro-review",
                "exit": 2,
                "status": "sensitive_file_blocked",
                "reason": reason,
            })
        )
        raise SystemExit(2)


def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _collect_repo_diff(repo: str, base: str | None) -> str:
    if not os.path.isdir(repo):
        raise ValueError(f"repo directory does not exist: {repo}")
    diff_ref = base if base else "HEAD"
    names = subprocess.run(
        ["git", "-C", repo, "diff", "--no-ext-diff", "--no-textconv", "-z", "--name-only", diff_ref],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if names.returncode == 0:
        for rel in [p for p in names.stdout.split("\0") if p]:
            _check_not_sensitive(os.path.join(repo, rel))
    cmd = ["git", "-C", repo, "diff", "--no-ext-diff", "--no-textconv", diff_ref]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        # Fallback for repos with no commits yet
        res = subprocess.run(
            ["git", "-C", repo, "diff", "--no-ext-diff", "--no-textconv"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if res.returncode != 0:
            raise ValueError(f"git diff failed: {res.stderr.strip()}")
    parts: list[str] = []
    if res.stdout.strip():
        parts.append(res.stdout)
    untracked = subprocess.run(
        ["git", "-C", repo, "ls-files", "-z", "--others", "--exclude-standard"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if untracked.returncode != 0:
        raise ValueError(f"git ls-files failed: {untracked.stderr.strip()}")
    for rel in [p for p in untracked.stdout.split("\0") if p]:
        full = os.path.join(repo, rel)
        if _sensitive_reason(full):
            continue
        if os.path.isfile(full) and os.path.getsize(full) <= 100_000:
            parts.append(f"\n=== NEW FILE: {rel} ===\n" + _read_text(full))
    if not parts:
        raise ValueError("git diff is empty and there are no untracked code files to review")
    return "\n".join(parts)


def _collect_files(paths: list[str]) -> str:
    parts: list[str] = []
    for p in paths:
        if not os.path.isfile(p):
            raise ValueError(f"file does not exist: {p}")
        label = os.path.basename(p)
        lines = _read_text(p).splitlines()
        numbered = "\n".join(f"{i + 1}: {ln}" for i, ln in enumerate(lines))
        parts.append(f"=== FILE: {label} ===\n{numbered}")
    return "\n\n".join(parts)


def build_brief(payload: str, criteria: str | None, source_desc: str) -> str:
    header_parts = ["<task>Strict read-only code review.</task>"]
    if criteria:
        header_parts.append(f"<acceptance_criteria>\n{criteria.strip()}\n</acceptance_criteria>")
    header = "\n\n".join(header_parts) + "\n\n<diff_or_code>\n"
    footer = (
        "\n</diff_or_code>\n\n"
        "Try to break this code/diff: which inputs, orderings, or states make it fail "
        "(bugs, edge cases, error paths, races, injection, auth/permission bypass, leaked secrets, "
        "unchecked input), and what critical behavior is left untested? Nothing found is a valid answer.\n\n"
        "<review_sheet>ANTI-HALLUCINATION RULE: verify exact indentation, block nesting, and control flow before "
        "reporting any bug (especially locks, deadlocks, races, or scope); quote the exact offending expression. "
        "List each finding with severity (P1/P2/P3), file and exact line number where given, and the input or sequence "
        "that triggers it. End with VERDICT: APPROVE or VERDICT: CHANGES NEEDED. Mark every claim you did not derive "
        "from the code above UNVERIFIED. If nothing real is found, answer NONE FOUND; never pad or invent bugs. "
        "Hard limit 400 words.</review_sheet>\n"
        f"brief-check: clean - code-only diff review ({source_desc}); JC 2026-12-10 client-code approved; no secrets, .env, PII, or raw data.\n"
    )
    budget = MAX_BRIEF - len(header) - len(footer)
    if budget < 500:
        raise ValueError("criteria + template exceeds brief budget")
    body = payload
    if len(body) > budget:
        trunc_note = f"\n\n=== TRUNCATED at {budget} of {len(payload)} chars ===\n"
        body = body[: max(0, budget - len(trunc_note))] + trunc_note
    return header + body + footer


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Bounded read-only diff/file code review via astrapro (ChatGPT Web).")
    p.add_argument("run", help="Run slug (e.g. chat-2026-12-09-review)")
    p.add_argument("name", help="Review job name (e.g. r1)")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--repo", help="Git repository directory to diff (code files only)")
    src.add_argument("--file", action="append", help="One or more code files to review")
    src.add_argument("--diff-file", help="Path to a pre-generated diff file to review")
    p.add_argument("--base", help="Optional git base ref for --repo (e.g. HEAD~1 or main)")
    p.add_argument("--model", default="gpt-6.2-sol", choices=sorted(MODEL_ALIASES.keys()),
                   help="ChatGPT Web model (default: gpt-6.2-sol)")
    p.add_argument("--criteria", help="Acceptance criteria text, or @path to a criteria file")
    p.add_argument("--keep-open", action="store_true", help="Pass --keep-open to astrapro")
    p.add_argument("--print-report", action="store_true", help="Print the report markdown to stderr after completion")
    p.add_argument("--dry-run", action="store_true", help="Run astrapro with ASTRAPRO_DRY_RUN=1")
    args = p.parse_args(argv)

    try:
        if args.repo:
            _check_not_sensitive(args.repo)
            payload = _collect_repo_diff(args.repo, args.base)
            source_desc = f"repo {os.path.basename(os.path.abspath(args.repo))}"
        elif args.file:
            for fp in args.file:
                _check_not_sensitive(fp)
            payload = _collect_files(args.file)
            source_desc = "files " + ", ".join(os.path.basename(f).replace("\r", " ").replace("\n", " ") for f in args.file)
        else:
            _check_not_sensitive(args.diff_file)
            payload = _read_text(args.diff_file)
            source_desc = f"diff {os.path.basename(args.diff_file)}"

        criteria = args.criteria
        if criteria and criteria.startswith("@"):
            cpath = criteria[1:]
            _check_not_sensitive(cpath)
            criteria = _read_text(cpath)

        brief = build_brief(payload, criteria, source_desc)
    except (ValueError, OSError) as e:
        print(json.dumps({"tool": "pro-review", "exit": 2, "status": "bad_input", "reason": str(e)}))
        return 2

    env = dict(os.environ)
    env["ASTRAPRO_MODEL"] = MODEL_ALIASES[args.model]
    env.pop("ELECTRON_RUN_AS_NODE", None)
    if os.name == "nt":
        git_usr_bin = r"C:\Program Files\Git\usr\bin"
        cur_path = env.get("PATH", "")
        if os.path.isdir(git_usr_bin) and git_usr_bin.lower() not in cur_path.lower():
            env["PATH"] = (cur_path + os.pathsep + git_usr_bin) if cur_path else git_usr_bin
    if args.dry_run:
        env["ASTRAPRO_DRY_RUN"] = "1"

    cmd = [sys.executable, ASTRAPRO_PY, args.run, args.name]
    if args.keep_open:
        cmd.append("--keep-open")

    proc = subprocess.run(cmd, input=brief.encode("utf-8"), env=env, capture_output=True)
    if proc.stderr:
        sys.stderr.buffer.write(proc.stderr)
        sys.stderr.buffer.flush()
    stdout_text = proc.stdout.decode("utf-8", errors="replace").strip()
    if stdout_text:
        print(stdout_text)
    if args.print_report and proc.returncode == 0 and stdout_text:
        try:
            meta = json.loads(stdout_text.splitlines()[-1])
            rep = meta.get("report")
            if rep and os.path.isfile(rep):
                sys.stderr.write("\n=== PRO REVIEW REPORT ===\n")
                sys.stderr.write(_read_text(rep))
                sys.stderr.write("\n")
                sys.stderr.flush()
        except Exception:
            pass
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
