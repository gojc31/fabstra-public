"""Offline tests for scripts/fabstra-review-round.py (T11, 2026-11-17).

No network, no real subprocess and no sleep: the codex probe seam (frr._codex_exec) and /usage
seam (frr._usage_status), the process seams
(frr._run, frr._popen) and the retry wait (frr._sleep) are replaced by recording fakes; the proxy
key comes from MODEL_ROUTER_KEY.

    python -m pytest -q -p no:cacheprovider tests/test_fabstra_review_round.py
"""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
_spec = importlib.util.spec_from_file_location(
    "fabstra_review_round", os.path.join(SCRIPTS, "fabstra-review-round.py"))
frr = importlib.util.module_from_spec(_spec)
sys.modules["fabstra_review_round"] = frr
_spec.loader.exec_module(frr)

SECRET = "sk" + "-test-SECRET-do-not-print-0123456789"

TASK = [
    "<task>",
    "Adversarially review this build. You are the red team - find what is WRONG.",
    "Review round: round 1 (scope=full, diff from build start)",
    "Acceptance criteria:",
    "- A1: it works",
    "</task>",
]
BUILD_SPEC = ["<build_spec>", "# T1 spec body", "Review round: not in task", "</build_spec>"]
PRIOR = ["<prior_findings>", "Review round: 1 for packet A", "N1 old finding | OPEN", "</prior_findings>"]
# a diff that carries whole-line tag strings: the bug of the 2026-11-17 run
CONTEXT = [
    "<context>",
    "Diff from build start:",
    "=== NEW FILE notes/review-template.md ===",
    "<task>",
    "template task",
    "</task>",
    "<context>",
    "template context",
    "</context>",
    "<review_scope>",
    "template scope",
    "</review_scope>",
    "--- a/x.py",
    "+++ b/x.py",
    "@@ -1 +1 @@",
    "-old",
    "+new",
    "</context>",
]
TAIL = [
    "<review_scope>",
    "Scope: full diff above.",
    "</review_scope>",
    "<grounding_rules>",
    "Ground every claim.",
    "</grounding_rules>",
    "<structured_output_contract>",
    "P1/P2/P3 findings.",
    "</structured_output_contract>",
]


def _write(path, lines, nl="\n"):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(nl.join(lines) + nl)
    return str(path)


def _lines(path):
    with open(path, "rb") as f:
        data = f.read()
    assert b"\r" not in data
    return data.decode("utf-8").split("\n")[:-1]


def _block(lines, open_idx):
    """Lines from open_idx through the matching close of that block, given the block is known."""
    tag = lines[open_idx][1:-1]
    return lines[open_idx:lines.index("</%s>" % tag, open_idx) + 1]


def _outside_context(lines):
    s = lines.index("<context>")
    tail = len(lines) - 1 - lines[::-1].index("<review_scope>")
    e = max(i for i in range(s, tail) if lines[i] == "</context>")
    return lines[:s + 1] + lines[e:]


# ---------------------------------------------------------------- build

def test_build_trap_diff_keeps_structure(tmp_path, capsys):
    base = _write(tmp_path / "r1.md", TASK + BUILD_SPEC + PRIOR + CONTEXT + TAIL, nl="\r\n")
    prior = _write(tmp_path / "prior.txt", ["Review round: 2", "N1 fixed? | VERIFY"])
    new = str(tmp_path / "r2.md")
    rc = frr.main(["build", "--base", base, "--out", new, "--prior", prior,
                   "--task-line", "Review round:=Review round: round 2 (scope=full)"])
    assert rc == 0
    out = _lines(new)
    # head sections in order, each tag line once outside the context body
    assert out[:6] == TASK[:2] + ["Review round: round 2 (scope=full)"] + TASK[3:]
    assert out[6:10] == BUILD_SPEC
    assert out[10:14] == ["<prior_findings>", "Review round: 2", "N1 fixed? | VERIFY", "</prior_findings>"]
    # context body byte-identical (trap tags kept inside it), tail intact
    assert out[14:14 + len(CONTEXT)] == CONTEXT
    assert out[14 + len(CONTEXT):] == TAIL
    outside = _outside_context(out)
    for tag in ("task", "build_spec", "prior_findings", "context", "review_scope"):
        assert outside.count("<%s>" % tag) == 1, tag
        assert outside.count("</%s>" % tag) == 1, tag
    # the parser sees the same sections in NEW
    doc = frr.parse_spec(out)
    assert [s.name for s in doc.sections] == ["task", "build_spec", "prior_findings", "context"]
    assert doc.lines[doc.tail_start:] == TAIL
    printed = capsys.readouterr().out
    assert "task" in printed and "context" in printed and "review_scope" in printed
    assert "bytes" in printed


def test_build_context_replaced_leaves_one_tag_line_each(tmp_path):
    base = _write(tmp_path / "r1.md", TASK + PRIOR + CONTEXT + TAIL)
    ctx = _write(tmp_path / "ctx.txt", ["fresh diff", "+line"])
    new = str(tmp_path / "r2.md")
    assert frr.main(["build", "--base", base, "--out", new, "--context", ctx]) == 0
    out = _lines(new)
    assert out == TASK + PRIOR + ["<context>", "fresh diff", "+line", "</context>"] + TAIL
    for tag in ("task", "prior_findings", "context", "review_scope"):
        assert out.count("<%s>" % tag) == 1
        assert out.count("</%s>" % tag) == 1


def test_build_context_file_with_tags_not_double_wrapped(tmp_path):
    base = _write(tmp_path / "r1.md", TASK + CONTEXT + TAIL)
    ctx = _write(tmp_path / "ctx.txt", ["<context>", "x", "</context>", ""])
    new = str(tmp_path / "r2.md")
    assert frr.main(["build", "--base", base, "--out", new, "--context", ctx]) == 0
    assert _lines(new) == TASK + ["<context>", "x", "</context>"] + TAIL


def test_build_task_line_replaces_first_match_inside_task_only(tmp_path):
    task = TASK[:3] + ["Review round: second line also matches"] + TASK[3:]
    base = _write(tmp_path / "r1.md", task + BUILD_SPEC + PRIOR + CONTEXT + TAIL)
    new = str(tmp_path / "r2.md")
    rc = frr.main(["build", "--base", base, "--out", new,
                   "--task-line", "Review round:=Review round: round 3",
                   "--task-line", "Acceptance criteria:=Acceptance criteria (round 3):"])
    assert rc == 0
    out = _lines(new)
    assert out[2] == "Review round: round 3"
    assert out[3] == "Review round: second line also matches"
    assert out[4] == "Acceptance criteria (round 3):"
    # same prefix outside <task> untouched
    assert "Review round: not in task" in out
    assert "Review round: 1 for packet A" in out


def test_build_task_line_missing_prefix_exit_2(tmp_path, capsys):
    base = _write(tmp_path / "r1.md", TASK + CONTEXT + TAIL)
    new = tmp_path / "r2.md"
    rc = frr.main(["build", "--base", base, "--out", str(new), "--task-line", "Nope:=x"])
    assert rc == 2
    assert not new.exists()
    assert "Nope:" in capsys.readouterr().err


def test_build_task_line_prefix_outside_task_is_missing(tmp_path):
    base = _write(tmp_path / "r1.md", TASK + PRIOR + CONTEXT + TAIL)
    rc = frr.main(["build", "--base", base, "--out", str(tmp_path / "r2.md"),
                   "--task-line", "N1 old finding=x"])
    assert rc == 2


def test_build_prior_inserted_after_build_spec_when_absent(tmp_path):
    base = _write(tmp_path / "r1.md", TASK + BUILD_SPEC + CONTEXT + TAIL)
    prior = _write(tmp_path / "p.txt", ["P1 new"])
    new = str(tmp_path / "r2.md")
    assert frr.main(["build", "--base", base, "--out", new, "--prior", prior]) == 0
    assert _lines(new) == TASK + BUILD_SPEC + ["<prior_findings>", "P1 new", "</prior_findings>"] + CONTEXT + TAIL


def test_build_prior_inserted_after_task_when_no_build_spec(tmp_path):
    base = _write(tmp_path / "r1.md", TASK + CONTEXT + TAIL)
    prior = _write(tmp_path / "p.txt", ["P1 new"])
    new = str(tmp_path / "r2.md")
    assert frr.main(["build", "--base", base, "--out", new, "--prior", prior]) == 0
    assert _lines(new) == TASK + ["<prior_findings>", "P1 new", "</prior_findings>"] + CONTEXT + TAIL


def test_build_prior_replaced_when_present(tmp_path):
    base = _write(tmp_path / "r1.md", TASK + BUILD_SPEC + PRIOR + CONTEXT + TAIL)
    prior = _write(tmp_path / "p.txt", ["<prior_findings>", "R2 rows", "</prior_findings>"])
    new = str(tmp_path / "r2.md")
    assert frr.main(["build", "--base", base, "--out", new, "--prior", prior]) == 0
    out = _lines(new)
    assert out == TASK + BUILD_SPEC + ["<prior_findings>", "R2 rows", "</prior_findings>"] + CONTEXT + TAIL
    assert "N1 old finding | OPEN" not in out


def test_build_refuses_to_overwrite_base(tmp_path, capsys):
    base = _write(tmp_path / "r1.md", TASK + CONTEXT + TAIL)
    before = open(base, "rb").read()
    same = os.path.join(str(tmp_path), ".", "r1.md")
    assert frr.main(["build", "--base", base, "--out", same]) == 2
    assert frr.main(["build", "--base", base, "--out", base]) == 2
    assert open(base, "rb").read() == before
    assert "overwrite" in capsys.readouterr().err


def test_build_rejects_spec_without_tail(tmp_path):
    base = _write(tmp_path / "r1.md", TASK + ["<context>", "diff", "</context>"])
    assert frr.main(["build", "--base", base, "--out", str(tmp_path / "r2.md")]) == 2


# O-P3-2: --tail-section NAME=FILE replaces a tail section's body the way --context does

def test_build_tail_section_review_scope_replaced(tmp_path, capsys):
    base = _write(tmp_path / "r1.md", TASK + PRIOR + CONTEXT + TAIL, nl="\r\n")
    scope = _write(tmp_path / "scope.txt", ["Scope: round 3 - only the fix diff.", "Do not re-review A1."])
    new = str(tmp_path / "r3.md")
    assert frr.main(["build", "--base", base, "--out", new, "--tail-section", "review_scope=" + scope]) == 0
    out = _lines(new)
    assert out == TASK + PRIOR + CONTEXT + ["<review_scope>", "Scope: round 3 - only the fix diff.",
                                            "Do not re-review A1.", "</review_scope>"] + TAIL[3:]
    # the trap <review_scope> inside the context body is untouched
    assert out[len(TASK) + len(PRIOR):len(TASK) + len(PRIOR) + len(CONTEXT)] == CONTEXT
    assert "review_scope" in capsys.readouterr().out


def test_build_tail_sections_repeatable_and_wrapped_file(tmp_path):
    base = _write(tmp_path / "r1.md", TASK + CONTEXT + TAIL)
    scope = _write(tmp_path / "scope.txt", ["", "<review_scope>", "S3", "</review_scope>", ""])
    rules = _write(tmp_path / "rules.txt", ["Ground every claim in a file:line."])
    ctx = _write(tmp_path / "ctx.txt", ["fresh diff"])
    new = str(tmp_path / "r3.md")
    assert frr.main(["build", "--base", base, "--out", new, "--context", ctx,
                     "--tail-section", "review_scope=" + scope,
                     "--tail-section", "grounding_rules=" + rules]) == 0
    assert _lines(new) == TASK + ["<context>", "fresh diff", "</context>",
                                  "<review_scope>", "S3", "</review_scope>",
                                  "<grounding_rules>", "Ground every claim in a file:line.", "</grounding_rules>"] \
        + TAIL[6:]


@pytest.mark.parametrize("arg", ["missing_section=%s", "context=%s", "task=%s", "=%s", "review_scope"])
def test_build_tail_section_absent_or_bad_exit_2(tmp_path, capsys, arg):
    base = _write(tmp_path / "r1.md", TASK + CONTEXT + TAIL)
    f = _write(tmp_path / "s.txt", ["x"])
    new = tmp_path / "r3.md"
    rc = frr.main(["build", "--base", base, "--out", str(new), "--tail-section", arg.replace("%s", f)])
    assert rc == 2
    assert not new.exists()
    assert capsys.readouterr().err.strip()


# ---------------------------------------------------------------- diff

def _bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def test_diff_modified_and_new_file_tree_layout(tmp_path, capsys):
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "pkg" / "a.txt"), b"one\ntwo\nthree\nfour\nfive\n")
    _bytes(str(root / "pkg" / "a.txt"), b"one\ntwo\nTHREE\nfour\nfive\n")
    _bytes(str(root / "pkg" / "new.txt"), b"hello\nworld\n")
    out = tmp_path / "d.diff"
    rc = frr.main(["diff", "--snapshot", str(snap), "--root", str(root), "--out", str(out),
                   "pkg/a.txt", "pkg/new.txt"])
    assert rc == 0
    text = out.read_bytes().decode("utf-8")
    assert "\r" not in text
    assert "--- a/pkg/a.txt\n+++ b/pkg/a.txt\n@@ -1,5 +1,5 @@\n one\n two\n-three\n+THREE\n four\n five\n" in text
    assert "=== NEW FILE pkg/new.txt ===\nhello\nworld\n" in text
    printed = capsys.readouterr().out
    assert "changed lines: 4" in printed  # 2 modified lines + 2 new-file lines


def test_diff_crlf_snapshot_vs_lf_target_is_clean(tmp_path, capsys):
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "same.md"), b"a\r\nb\r\nc\r\n")
    _bytes(str(root / "same.md"), b"a\nb\nc\n")
    _bytes(str(snap / "mod.md"), b"l1\r\nl2\r\nl3\r\nl4\r\n")
    _bytes(str(root / "mod.md"), b"l1\nl2\nL3\nl4\n")
    out = tmp_path / "d.diff"
    rc = frr.main(["diff", "--snapshot", str(snap), "--root", str(root), "--out", str(out),
                   "same.md", "mod.md"])
    assert rc == 0
    text = out.read_bytes().decode("utf-8")
    assert "\r" not in text
    assert "same.md" not in text  # CRLF-only difference is no difference
    assert "-l3\n+L3\n" in text
    assert "-l1" not in text and "-l2" not in text and "-l4" not in text
    assert "changed lines: 2" in capsys.readouterr().out


def test_diff_flat_layout_fallback_by_basename(tmp_path, capsys):
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "x.py"), b"v = 1\n")
    _bytes(str(root / "deep" / "dir" / "x.py"), b"v = 2\n")
    out = tmp_path / "d.diff"
    assert frr.main(["diff", "--snapshot", str(snap), "--root", str(root), "--out", str(out),
                     "deep/dir/x.py"]) == 0
    text = out.read_text(encoding="utf-8")
    assert "--- a/deep/dir/x.py\n+++ b/deep/dir/x.py\n" in text and "-v = 1\n+v = 2\n" in text
    # O-P3-1: the flat fallback is announced, never silent
    assert "diff: deep/dir/x.py <- snapshot/x.py (flat)" in capsys.readouterr().out.splitlines()
    out2 = tmp_path / "d2.diff"
    assert frr.main(["diff", "--snapshot", str(snap), "--root", str(root), "--out", str(out2),
                     "--snapshot-layout", "tree", "deep/dir/x.py"]) == 0
    assert "=== NEW FILE deep/dir/x.py ===" in out2.read_text(encoding="utf-8")
    assert "(flat)" not in capsys.readouterr().out


def test_diff_tree_hit_prints_no_flat_note(tmp_path, capsys):
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "a" / "x.py"), b"v = 1\n")
    _bytes(str(root / "a" / "x.py"), b"v = 2\n")
    assert frr.main(["diff", "--snapshot", str(snap), "--root", str(root), "--out", str(tmp_path / "d"),
                     "a/x.py"]) == 0
    assert "(flat)" not in capsys.readouterr().out


def test_diff_skill_md_collision_exit_2(tmp_path, capsys):
    # Opus's O-P3-1 probe: one flat SKILL.md snapshot, two listed SKILL.md paths
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "SKILL.md"), b"old fabstra skill\n")
    _bytes(str(root / "skills" / "fabstra" / "SKILL.md"), b"new fabstra skill\n")
    _bytes(str(root / "skills" / "newskill" / "SKILL.md"), b"brand new skill\n")
    out = tmp_path / "d.diff"
    rc = frr.main(["diff", "--snapshot", str(snap), "--root", str(root), "--out", str(out),
                   "skills/fabstra/SKILL.md", "skills/newskill/SKILL.md"])
    assert rc == 2
    assert not out.exists()
    err = capsys.readouterr().err
    assert "skills/fabstra/SKILL.md" in err and "skills/newskill/SKILL.md" in err


def test_diff_flat_basename_shared_with_tree_hit_exit_2(tmp_path, capsys):
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "skills" / "fabstra" / "SKILL.md"), b"tree copy\n")
    _bytes(str(snap / "SKILL.md"), b"flat copy\n")
    _bytes(str(root / "skills" / "fabstra" / "SKILL.md"), b"x\n")
    _bytes(str(root / "skills" / "other" / "SKILL.md"), b"y\n")
    out = tmp_path / "d.diff"
    rc = frr.main(["diff", "--snapshot", str(snap), "--root", str(root), "--out", str(out),
                   "skills/fabstra/SKILL.md", "skills/other/SKILL.md"])
    assert rc == 2 and not out.exists()
    err = capsys.readouterr().err
    assert "skills/other/SKILL.md" in err and "skills/fabstra/SKILL.md" in err


# ---------------------------------------------------------------- growth
# Real git repos in tmp_path; nothing here touches a repo outside it.

def _code(n, tag="v"):
    return b"".join(b"%s_%d = %d\n" % (tag.encode(), i, i) for i in range(n))


def _git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert r.returncode == 0, r.stderr
    return r.stdout.decode("utf-8").strip()


def _commit(repo, msg="c"):
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--allow-empty", "-m", msg)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    """A repo with one committed 300-line file; repo.base is that commit."""
    class Repo(type(tmp_path)):
        pass
    r = Repo(tmp_path / "repo")
    r.mkdir()
    _git(r, "init", "-q")
    _bytes(str(r / "old" / "kept.py"), _code(300, "kept"))
    r.base = _commit(r, "base")
    return r


def _growth(capsys, *args):
    """(exit code, stdout lines, stderr) of one growth call."""
    capsys.readouterr()
    rc = frr.main(["growth"] + [str(a) for a in args])
    cap = capsys.readouterr()
    return rc, cap.out.splitlines(), cap.err


def _git_growth(capsys, repo, *args):
    return _growth(capsys, "--root", repo, "--base", repo.base, *args)


def test_growth_git_stop_names_the_biggest_files(repo, capsys):
    _bytes(str(repo / "src" / "app.py"), _code(400))
    rc, first, err = _git_growth(capsys, repo)
    assert (rc, err) == (0, "")
    assert first == ["growth base=%s loc=400+0 removed=0 files=1" % repo.base[:12]]
    _bytes(str(repo / "src" / "app.py"), _code(700))
    for i in range(6):
        _bytes(str(repo / "src" / ("m%d.py" % i)), _code(30 + i, "m%d" % i))
    _bytes(str(repo / "src" / "m6.py"), _code(5, "m6"))
    _bytes(str(repo / "tests" / "test_big.py"), _code(800, "t"))
    rc, out, _ = _git_growth(capsys, repo, "--round1", first[0])
    assert rc == 3
    assert out[0] == ("growth base=%s loc=900+800 removed=0 files=9 round1=400 grew=+500 (125%%) STOP"
                      % repo.base[:12])
    assert out[1:] == ["  +700 src/app.py", "  +35 src/m5.py", "  +34 src/m4.py", "  +33 src/m3.py",
                       "  +32 src/m2.py"]


def test_growth_git_small_growth_and_shrinking_continue(repo, capsys):
    _bytes(str(repo / "app.py"), _code(400))
    first = _git_growth(capsys, repo)[1][0]
    _bytes(str(repo / "app.py"), _code(420))
    rc, out, _ = _git_growth(capsys, repo, "--round1", first)
    assert rc == 0 and out == [first.replace("400+0", "420+0") + " round1=400 grew=+20 (5%) continue"]
    # a pasted line that already has round1= passes that value on, not its own loc
    _bytes(str(repo / "app.py"), _code(380))
    rc, out, _ = _git_growth(capsys, repo, "--round1", out[0])
    assert rc == 0 and out[0].endswith(" round1=400 grew=-20 (-5%) continue")


@pytest.mark.parametrize("r1,now,tail,rc", [
    (400, 600, "grew=+200 (50%) continue", 0),
    (400, 601, "grew=+201 (50%) STOP", 3),
    (100, 200, "grew=+100 (100%) continue", 0),
    (100, 201, "grew=+101 (101%) STOP", 3),
    (1000, 1400, "grew=+400 (40%) continue", 0),
    (0, 100, "grew=+100 (new) continue", 0),
    (0, 101, "grew=+101 (new) STOP", 3),
    (0, 0, "grew=+0 (new) continue", 0),
])
def test_growth_boundaries(repo, capsys, r1, now, tail, rc):
    _bytes(str(repo / "app.py"), _code(now))
    line = "growth base=%s loc=%d+7 removed=3 files=2" % (repo.base[:12], r1)
    got, out, _ = _git_growth(capsys, repo, "--round1", line)
    assert got == rc and out[0].endswith(" round1=%d %s" % (r1, tail))


def test_growth_test_files_only_continue(repo, capsys):
    _bytes(str(repo / "app.py"), _code(400))
    first = _git_growth(capsys, repo)[1][0]
    _bytes(str(repo / "tests" / "x.py"), _code(500, "t"))
    rc, out, _ = _git_growth(capsys, repo, "--round1", first)
    assert rc == 0 and " loc=400+500 " in out[0] and out[0].endswith("grew=+0 (0%) continue")


def test_growth_unstaged_move_adds_nothing(repo, capsys):
    os.makedirs(str(repo / "new"))
    os.replace(str(repo / "old" / "kept.py"), str(repo / "new" / "kept.py"))
    for paths in ([], ["new"]):  # a PATH limit does not turn the move into new code
        rc, out, _ = _git_growth(capsys, repo, *paths)
        assert rc == 0 and out[0].endswith(" loc=0+0 removed=0 files=1")


def test_growth_committed_staged_unstaged_untracked_all_count(repo, capsys):
    _bytes(str(repo / "a.py"), _code(10, "a"))
    _commit(repo)
    _bytes(str(repo / "b.py"), _code(20, "b"))
    _git(repo, "add", "b.py")
    _bytes(str(repo / "old" / "kept.py"), _code(295, "kept") + _code(40, "more"))
    _bytes(str(repo / "c.py"), _code(80, "c"))
    assert _git_growth(capsys, repo)[1][0].endswith(" loc=150+0 removed=5 files=4")


def test_growth_not_counted_and_crlf(repo, capsys):
    _bytes(str(repo / "web" / "package-lock.json"), _code(50))
    _bytes(str(repo / ".fabstra" / "RUN-x.md"), _code(50))
    _bytes(str(repo / "logo.bin"), b"\x00\x01\n" * 50)
    _bytes(str(repo / "old" / "kept.py"), _code(300, "kept").replace(b"\n", b"\r\n"))
    assert _git_growth(capsys, repo)[1][0].endswith(" loc=0+0 removed=0 files=0")


@pytest.mark.parametrize("path,kind", [
    ("latest.py", "prod"), ("contest/x.ts", "prod"), ("attestation.py", "prod"), ("docs/a.md", "prod"),
    ("db/1.sql", "prod"), ("src/tests", "prod"), ("testing/x.py", "prod"), ("src/my_tests.py", "prod"),
    ("foo.test.ts", "test"), ("tests/x.py", "test"), ("a/__tests__/b.js", "test"), ("pkg/x_test.go", "test"),
    ("test_x.py", "test"), ("a/b.spec.tsx", "test"), ("a/conftest.py", "test"), ("a/b.snap", "test"),
    ("e2e/x.ts", "test"), ("go/testdata/x.txt", "test"), ("a/fixtures/x.json", "test"),
    ("a/.fabstra/x.py", None), ("yarn.lock", None), ("tests/uv.lock", None), ("a/go.sum", None),
])
def test_growth_kind(path, kind):
    assert frr._growth_kind(path) == kind


def test_growth_sub_folder_root_and_path_limit(repo, capsys):
    _bytes(str(repo / "src" / "a.py"), _code(10, "a"))
    _bytes(str(repo / "src2" / "b.py"), _code(20, "b"))
    line = _growth(capsys, "--root", repo / "old", "--base", repo.base)[1][0]
    assert line.endswith(" loc=30+0 removed=0 files=2")
    # paths are relative to the top level and match whole segments
    line = _growth(capsys, "--root", repo / "old", "--base", repo.base, "./src")[1][0]
    assert line.endswith(" loc=10+0 removed=0 files=1")
    # options before and after the paths both parse
    rc, out, _ = _growth(capsys, "src", "src2/b.py", "--root", repo, "--base", repo.base, "--round1", line)
    assert rc == 0 and " loc=30+0 " in out[0]
    rc, out, err = _git_growth(capsys, repo, "srcc")
    assert (rc, out) == (2, []) and "srcc" in err  # a typo is never a count of 0
    assert _git_growth(capsys, repo, "../repo/src")[0] == 2


def test_growth_linked_worktree_and_repo_without_index(repo, tmp_path, capsys):
    wt = tmp_path / "wt"
    _git(repo, "worktree", "add", "-q", str(wt))
    _bytes(str(wt / "n.py"), _code(12))
    assert _growth(capsys, "--root", wt, "--base", repo.base)[1][0].endswith(" loc=12+0 removed=0 files=1")
    os.remove(str(repo / ".git" / "index"))
    assert _git_growth(capsys, repo)[1][0].endswith(" loc=0+0 removed=0 files=0")
    assert not (repo / ".git" / "index").exists()


def test_growth_leaves_repo_and_temp_untouched(repo, tmp_path, capsys, monkeypatch):
    def objects():
        return sum(len(f) for _, _, f in os.walk(str(repo / ".git" / "objects")))
    _bytes(str(repo / "a.py"), _code(10, "a"))
    _git(repo, "add", "a.py")
    _bytes(str(repo / "a.py"), _code(15, "a"))
    _bytes(str(repo / "b.py"), _code(10, "b"))
    tmp = tmp_path / "tmp"
    tmp.mkdir()
    monkeypatch.setattr(frr.tempfile, "tempdir", str(tmp))
    # an inherited GIT_* pointer must not redirect the count
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "elsewhere"))
    status = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], stdout=subprocess.PIPE,
                            env={k: v for k, v in os.environ.items() if k != "GIT_INDEX_FILE"}).stdout
    before = ((repo / ".git" / "index").read_bytes(), objects())
    assert _git_growth(capsys, repo)[1][0].endswith(" loc=25+0 removed=0 files=2")
    assert ((repo / ".git" / "index").read_bytes(), objects()) == before
    assert os.listdir(str(tmp)) == [] and not (tmp_path / "elsewhere").exists()
    monkeypatch.delenv("GIT_INDEX_FILE")
    assert subprocess.run(["git", "-C", str(repo), "status", "--porcelain"],
                          stdout=subprocess.PIPE).stdout == status


@pytest.mark.parametrize("verb", ["rev-parse", "add", "diff"])
def test_growth_failed_git_call_exit_2(repo, tmp_path, capsys, monkeypatch, verb):
    tmp = tmp_path / "tmp"
    tmp.mkdir()
    monkeypatch.setattr(frr.tempfile, "tempdir", str(tmp))
    real = frr._run

    def fake(argv, **kw):
        if verb in argv:
            return subprocess.CompletedProcess(argv, 1, b"", b"fatal: boom\n")
        return real(argv, **kw)
    monkeypatch.setattr(frr, "_run", fake)
    rc, out, err = _git_growth(capsys, repo)
    assert (rc, out) == (2, []) and "boom" in err
    assert os.listdir(str(tmp)) == []


def test_growth_bad_input_exit_2(repo, tmp_path, capsys):
    plain = tmp_path / "plain"
    plain.mkdir()
    good = "growth base=%s loc=400+0 removed=0 files=1" % repo.base[:12]
    for args, word in [
        (["--root", repo, "--base", "nope"], "nope"),
        (["--root", repo, "--base", ""], "single revision"),
        (["--root", plain, "--base", "HEAD"], "not a git repository"),
        (["--root", tmp_path / "absent", "--base", "HEAD"], "growth:"),
        (["--root", repo, "--base", repo.base, "--round1", good.replace(repo.base[:12], "0" * 12)],
         "different points"),
        (["--root", repo, "--base", repo.base, "--round1", good.replace(repo.base[:12], "snapshot")],
         "different points"),
        (["--root", repo, "--base", repo.base, "--round1", "400"], "--round1"),
        (["--root", repo, "--base", repo.base, "--round1", ""], "--round1"),
        (["--root", repo, "--base", repo.base, "--round1", good + " round1=40"], "--round1"),
        (["--root", repo, "--snapshot", plain], "FILE"),
        (["--root", repo, "--snapshot", tmp_path / "absent", "old/kept.py"], "absent"),
        (["--root", tmp_path / "absent", "--snapshot", repo, "old/kept.py"], "absent"),
        (["--root", repo, "--snapshot", plain, "gone.py"], "growth: gone.py is in neither"),
    ]:
        rc, out, err = _growth(capsys, *args)
        assert (rc, out) == (2, []) and word in err, args
    for args in (["--root", str(repo)], ["--root", str(repo), "--base", "HEAD", "--snapshot", str(plain)]):
        with pytest.raises(SystemExit) as e:
            frr.main(["growth"] + args)
        assert e.value.code == 2


def test_growth_snapshot_stop_and_continue(tmp_path, capsys):
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "a.py"), _code(50))
    _bytes(str(root / "a.py"), _code(50) + _code(100, "more"))
    _bytes(str(root / "new.py"), _code(300, "n"))
    args = ["--root", root, "--snapshot", snap]
    rc, first, err = _growth(capsys, *args, "a.py", "new.py")
    assert (rc, err) == (0, "") and first == ["growth base=snapshot loc=400+0 removed=0 files=2"]
    _bytes(str(root / "new.py"), _code(320, "n"))
    rc, out, _ = _growth(capsys, *args, "--round1", first[0], "a.py", "new.py")
    assert rc == 0 and out[0].endswith(" loc=420+0 removed=0 files=2 round1=400 grew=+20 (5%) continue")
    _bytes(str(root / "new.py"), _code(800, "n"))
    rc, out, _ = _growth(capsys, *args, "--round1", out[0], "a.py", "new.py")
    assert rc == 3 and out[0].endswith(" round1=400 grew=+500 (125%) STOP")
    assert out[1:] == ["  +800 new.py", "  +100 a.py"]


def test_growth_snapshot_counting_rules(tmp_path, capsys):
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "gone.py"), _code(30))                              # deleted: removed lines
    _bytes(str(snap / "crlf.py"), _code(20).replace(b"\n", b"\r\n"))      # CR only: nothing
    _bytes(str(root / "crlf.py"), _code(20))
    _bytes(str(snap / "same.py"), b"pass\n" * 400)                        # repeated lines: only the growth
    _bytes(str(root / "same.py"), b"pass\n" * 410 + b"end\n")
    _bytes(str(root / "logo.bin"), b"\x00\n" * 9)
    _bytes(str(root / "yarn.lock"), _code(9))
    _bytes(str(root / "tests" / "x.py"), _code(7))
    rc, out, _ = _growth(capsys, "--root", root, "--snapshot", snap, "gone.py", "crlf.py", "same.py",
                         "logo.bin", "yarn.lock", "tests/x.py", "./tests/x.py")
    assert rc == 0 and out == ["growth base=snapshot loc=11+7 removed=30 files=3"]


def test_growth_snapshot_flat_note_and_ambiguity(tmp_path, capsys):
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "x.py"), _code(5))
    _bytes(str(root / "a" / "x.py"), _code(8))
    _bytes(str(root / "b" / "x.py"), _code(9))
    rc, out, err = _growth(capsys, "--root", root, "--snapshot", snap, "a/x.py")
    assert rc == 0 and out == ["growth base=snapshot loc=3+0 removed=0 files=1"]
    assert "a/x.py <- snapshot/x.py (flat)" in err
    rc, out, err = _growth(capsys, "--root", root, "--snapshot", snap, "a/x.py", "b/x.py")
    assert (rc, out) == (2, []) and err.startswith("growth: ambiguous snapshot match")


# ---------------------------------------------------------------- quota
# Native-home quota (2026-12-03): the fake `codex` is injected at the frr._codex_exec seam (it gets
# the real argv/env and returns (stdout, stderr, returncode) or None for a timeout); /usage at
# frr._usage_status; homes are real dirs under tmp_path (frr.HOME_ROOT / frr.FAST_PIN monkeypatched).

OK = ("PROBE-OK\n", "", 0)
LIMIT = ("", "ERROR: You've hit your usage limit. Upgrade to Pro or try again later. tok-SECRET-XYZ", 1)
# F3 (2026-12-04): the JSON form must END the line, so the no-leak marker sits inside the object
R429 = ("", 'stream error: unexpected status 429 Too Many Requests: {"error": {"type": "usage_limit_reached", '
            '"message": "detail-QQQ"}}', 1)
WEIRD = ("", "stream disconnected before completion: detail-ZZZ", 1)
TRANSPORT_429 = ("", "ERROR: stream error: connection refused after 429 ms; Too Many Requests; rate limit "
                     "headers missing", 1)
WAIT_LINE = ("quota: every home x model answered a quota form; probing again in %d s "
             "(transient cooldown check)")


class FakeCodex:
    """Replies per (home name, model): one reply for every probe, or a list consumed one per probe."""

    def __init__(self, replies, default=LIMIT):
        self.replies = {k: (list(v) if isinstance(v, list) else v) for k, v in replies.items()}
        self.default = default
        self.calls = []

    def __call__(self, argv, env, timeout):
        home = os.path.basename(env["CODEX_HOME"])
        name = "codex" if home == ".codex" else home[len(".codex-"):]
        model = argv[argv.index("-m") + 1]
        self.calls.append({"argv": list(argv), "home": name, "model": model, "env": env, "timeout": timeout})
        r = self.replies.get((name, model), self.default)
        if isinstance(r, list):
            r = r.pop(0)
        return r


def _homes(monkeypatch, tmp_path, names=("pro", "codex", "biz"), pin=None, usage=None):
    """Create ~/.codex-<name> dirs with auth.json under tmp_path; usage maps name -> /usage status."""
    for n in names:
        d = tmp_path / (".codex" if n == "codex" else ".codex-" + n)
        d.mkdir()
        (d / "auth.json").write_text('{"tokens": {"access_token": "%s"}}' % SECRET, encoding="utf-8")
    pin_path = tmp_path / ".codex-fast-pin"
    if pin is not None:
        pin_path.write_text(pin, encoding="utf-8")
    monkeypatch.setattr(frr, "HOME_ROOT", str(tmp_path))
    monkeypatch.setattr(frr, "FAST_PIN", str(pin_path))
    usage = usage or {}
    monkeypatch.setattr(frr, "_usage_status", lambda d: usage.get(
        "codex" if os.path.basename(d) == ".codex" else os.path.basename(d)[len(".codex-"):], 200))


@pytest.fixture
def key_env(monkeypatch):
    monkeypatch.setenv("MODEL_ROUTER_KEY", SECRET)


@pytest.fixture(autouse=True)
def waits(monkeypatch):
    """No test ever sleeps: every quota retry wait is recorded here instead."""
    rec = []
    monkeypatch.setattr(frr, "_sleep", rec.append)
    return rec


def test_quota_all_quota_twice_exit_0(monkeypatch, tmp_path, capsys, waits):
    _homes(monkeypatch, tmp_path)
    fake = FakeCodex({("codex", "gpt-6.3-astra"): R429})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota"]) == 0
    cap = capsys.readouterr()
    one = ["%s gpt-6.3-astra quota" % h for h in ("pro", "codex", "biz")]
    assert cap.out.splitlines() == one + [WAIT_LINE % 60] + one
    assert waits == [60] and cap.err == ""
    everything = cap.out + cap.err
    assert SECRET not in everything and "XYZ" not in everything and "QQQ" not in everything
    assert len(fake.calls) == 6
    for c in fake.calls:
        assert c["argv"][1:] == ["exec", "--skip-git-repo-check", "-s", "read-only", "-m", c["model"],
                                 "-c", "model_reasoning_effort=low", "Reply with exactly: PROBE-OK"]
        assert c["env"]["CODEX_DIRECT"] == "1" and c["timeout"] == 120
        assert os.path.dirname(c["env"]["CODEX_HOME"]) == str(tmp_path)


def test_quota_one_ok_exit_1_immediately(monkeypatch, tmp_path, capsys, waits):
    _homes(monkeypatch, tmp_path)
    fake = FakeCodex({("codex", "gpt-6.3-astra"): ("secret-answer\nPROBE-OK\n", "", 0)})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 1
    out = capsys.readouterr().out
    assert out.splitlines() == ["pro gpt-6.3-astra quota", "codex gpt-6.3-astra ok"]
    assert "secret-answer" not in out and waits == [] and len(fake.calls) == 2


def test_quota_ok_on_second_round_exit_1(monkeypatch, tmp_path, capsys, waits):
    _homes(monkeypatch, tmp_path, names=("pro",))
    fake = FakeCodex({("pro", "gpt-6.3-astra"): [LIMIT, OK]})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 1
    assert waits == [0]
    assert capsys.readouterr().out.splitlines()[-1] == "pro gpt-6.3-astra ok"


@pytest.mark.parametrize("reply", [WEIRD, None, ("", "", 1), TRANSPORT_429])
def test_quota_one_unknown_exit_2(monkeypatch, tmp_path, capsys, waits, reply):
    _homes(monkeypatch, tmp_path)
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({("biz", "gpt-6.3-astra"): reply}))
    assert frr.main(["quota"]) == 2
    out = capsys.readouterr().out
    assert "biz gpt-6.3-astra unknown" in out.splitlines()
    assert "ZZZ" not in out and waits == []


def test_quota_unknown_on_second_round_exit_2(monkeypatch, tmp_path, waits):
    _homes(monkeypatch, tmp_path, names=("biz",))
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({("biz", "gpt-6.3-astra"): [LIMIT, None]}))
    assert frr.main(["quota", "--retry-wait", "0"]) == 2
    assert waits == [0]


def test_quota_401_home_excluded(monkeypatch, tmp_path, capsys, waits):
    _homes(monkeypatch, tmp_path, names=("pro", "biz", "dave"),
           pin="until=2099-01-01\nhomes=biz dave\n", usage={"dave": 401})
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "dave revoked (usage 401) - excluded"
    assert {c["home"] for c in fake.calls} == {"biz", "pro"}
    # fast-pin homes first, de-duplicated (biz is pinned and always-on)
    assert [c["home"] for c in fake.calls][:4] == ["biz", "pro", "biz", "pro"]


def test_quota_no_eligible_home_exit_2(monkeypatch, tmp_path, capsys, waits):
    _homes(monkeypatch, tmp_path, names=("pro",), usage={"pro": 401})
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota"]) == 2
    assert fake.calls == [] and "no eligible Codex home" in capsys.readouterr().err


def test_quota_no_home_dirs_at_all_exit_2(monkeypatch, tmp_path, waits):
    _homes(monkeypatch, tmp_path, names=())
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota"]) == 2 and fake.calls == []


def test_quota_expired_pin_homes_dropped(monkeypatch, tmp_path, waits):
    _homes(monkeypatch, tmp_path, names=("biz", "dave"), pin="until=2000-01-01\nhomes=dave\n")
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 0
    assert {c["home"] for c in fake.calls} == {"biz"}


def test_quota_port_is_ignored_and_timeout_passed(monkeypatch, tmp_path, waits):
    _homes(monkeypatch, tmp_path, names=("pro",))
    fake = FakeCodex({}, default=OK)
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--port", "9999", "--probe-timeout", "7", "--models", "gpt-6.2-sol"]) == 1
    assert fake.calls[0]["timeout"] == 7


@pytest.mark.parametrize("reply,kind", [
    (OK, "ok"), (LIMIT, "quota"), (R429, "quota"),
    (("  PROBE-OK  \r\n", "", 0), "ok"),
    (("", "Error: usage_limit_reached", 1), "unknown"),  # bare words, not a JSON-ish type/code value
    (("", '{"type": "rate_limit_reached"}', 1), "quota"),
    (("", "429 Too Many Requests: You've hit your usage limit", 1), "unknown"),  # not the anchored form
    # unrelated numbers and transport errors are not account quota
    (TRANSPORT_429, "unknown"),
    (("", "connection refused after 429 ms", 1), "unknown"),
    (("", "429 Too Many Requests", 1), "unknown"),
    (("", "rate limit exceeded, retry later", 1), "unknown"),
    (WEIRD, "unknown"), (None, "unknown"), (("", "401 Unauthorized", 1), "unknown"),
    (("", "PROBE-OK", 0), "unknown"),  # PROBE-OK on stderr (the echoed prompt) is not ok
    # an echoed prompt followed by a stream failure: not ok, not quota
    (("user\nReply with exactly: PROBE-OK\n", "stream disconnected before completion", 1), "unknown"),
    (("PROBE-OK\n", "stream disconnected before completion", 1), "unknown"),  # exit status counts
    # exit 0 without an exact PROBE-OK line -> unknown, even with quota text
    (("PROBE-OK.\n", "", 0), "unknown"),
    (("Reply with exactly: PROBE-OK\n", "", 0), "unknown"),
    (("You've hit your usage limit\n", "", 0), "unknown"),
])
def test_classify_probe(reply, kind):
    assert frr._classify_probe(reply) == kind


def test_probe_exception_is_unknown_and_not_printed(monkeypatch, tmp_path, capsys, waits):
    _homes(monkeypatch, tmp_path, names=("pro",))

    def boom(argv, env, timeout):
        raise RuntimeError("leak " + SECRET)
    monkeypatch.setattr(frr, "_codex_exec", boom)
    assert frr.main(["quota", "--models", "gpt-6.2-sol"]) == 2
    cap = capsys.readouterr()
    assert SECRET not in cap.out + cap.err and cap.out.splitlines() == ["pro gpt-6.2-sol unknown"]


def test_quota_needs_no_proxy_key(monkeypatch, tmp_path, waits):
    monkeypatch.delenv("MODEL_ROUTER_KEY", raising=False)
    monkeypatch.setenv("CLIPROXY_DIR", str(tmp_path / "missing"))
    _homes(monkeypatch, tmp_path, names=("pro",))
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({}, default=OK))
    assert frr.main(["quota"]) == 1


def test_redact_key_and_sk_runs():
    frr._set_secrets(["proxy-key-ABCDEFG"])
    try:
        sk_short = "sk" + "-short"
        s = frr._redact("a proxy-key-ABCDEFG b " + "sk" + "-proj-abcdefghij0123456789 c task-list risk-free " + sk_short)
        assert s == "a *** b *** c task-list risk-free " + sk_short
    finally:
        frr._set_secrets([])


def test_extract_and_diff_written_files_redacted(monkeypatch, key_env, tmp_path):
    p = tmp_path / "r.md.out"
    p.write_text(json.dumps(_result_obj(result="found key " + SECRET + " and " + "sk" + "-live-abcdefghijklmnop12")) + "\n",
                 encoding="utf-8")
    dest = tmp_path / "f.md"
    assert frr.main(["extract", "--out", str(p), "--findings", str(dest)]) == 0
    assert dest.read_text(encoding="utf-8") == "found key *** and ***"
    snap, root = tmp_path / "snap", tmp_path / "root"
    _bytes(str(snap / "k.py"), b"K = 1\n")
    _bytes(str(root / "k.py"), ('K = "%s"\n' % SECRET).encode())
    out = tmp_path / "d.diff"
    assert frr.main(["diff", "--snapshot", str(snap), "--root", str(root), "--out", str(out), "k.py"]) == 0
    text = out.read_text(encoding="utf-8")
    assert SECRET not in text and '+K = "***"' in text


# ---------------------------------------------------------------- extract

RESULT_TEXT = "## (1) Acceptance criteria\n\nAll met.\n\n## (2) Findings\n\nP2-1 something \u2014 wrong\n"


def _result_obj(**over):
    obj = {
        "duration_api_ms": 430449, "stop_reason": "end_turn", "session_id": "s-1",
        "total_cost_usd": 1.440034,
        "usage": {"input_tokens": 60, "cache_creation_input_tokens": 170843,
                  "cache_read_input_tokens": 968895, "output_tokens": 19590},
        "modelUsage": {"gpt-6.1-sol": {"inputTokens": 60, "outputTokens": 19590,
                                       "cacheReadInputTokens": 968895, "costUSD": 1.440034}},
        "is_error": False, "num_turns": 22, "subtype": "success", "api_error_status": None,
        "result": RESULT_TEXT, "type": "result", "duration_ms": 463897,
    }
    obj.update(over)
    return obj


WARNINGS = (
    "Warning: Advisor disabled \u2014 base model 'gpt-6.1-sol' has no advisor rank in the model catalog.\n"
    '[claude-code:unrecognized_model] {"model":"gpt-6.1-sol","query_source":"sdk"}\n'
)


def _out_file(tmp_path, obj, name="fabstra-review-x-r3.md.out", prefix=WARNINGS):
    p = tmp_path / name
    body = prefix + (json.dumps(obj) + "\n" if obj is not None else "")
    p.write_bytes(body.encode("utf-8"))
    return p


def test_extract_real_shape(tmp_path, capsys):
    p = _out_file(tmp_path, _result_obj())
    assert frr.main(["extract", "--out", str(p)]) == 0
    out = capsys.readouterr().out
    assert out == ("api-seat model=gpt-6.1-sol effort=? s=464 in=60 out=19590 cache=968895 "
                   "(Claude Code estimate (Opus rates) $1.44)\n")
    findings = tmp_path / "fabstra-review-x-r3-findings-sol.md"
    assert findings.read_bytes().decode("utf-8") == RESULT_TEXT


def test_extract_findings_path_and_last_result_object(tmp_path, capsys):
    p = tmp_path / "run.md.out"
    first = _result_obj(result="old", duration_ms=1000)
    p.write_text(WARNINGS + json.dumps(first) + "\nnoise\n" + json.dumps(_result_obj(), indent=2) + "\n",
                 encoding="utf-8")
    dest = tmp_path / "sub" / "f.md"
    assert frr.main(["extract", "--out", str(p), "--findings", str(dest)]) == 0
    assert dest.read_text(encoding="utf-8") == RESULT_TEXT
    assert "s=464 " in capsys.readouterr().out


@pytest.mark.parametrize("over,why", [
    ({"subtype": "error_max_turns"}, "subtype"),
    ({"is_error": True}, "is_error"),
    ({"result": ""}, "empty"),
])
def test_extract_error_cases_exit_4(tmp_path, capsys, over, why):
    p = _out_file(tmp_path, _result_obj(**over))
    assert frr.main(["extract", "--out", str(p)]) == 4
    assert why in capsys.readouterr().out
    assert not (tmp_path / "fabstra-review-x-r3-findings-sol.md").exists()


def test_extract_no_json_exit_4(tmp_path, capsys):
    p = _out_file(tmp_path, None)  # only the warning lines; the inline {...} is not top-level
    assert frr.main(["extract", "--out", str(p)]) == 4
    assert "no result JSON" in capsys.readouterr().out


@pytest.mark.parametrize("indent", [2, None])
def test_extract_nested_success_in_array_never_overrides_failed_result(tmp_path, capsys, indent):
    # Sol's F5 case: the real top-level result failed; a later array holds a success-shaped object
    failed = _result_obj(subtype="error_max_turns", is_error=True, result="")
    decoy = [_result_obj(result="FABRICATED")]
    p = tmp_path / "x.md.out"
    p.write_text(WARNINGS + json.dumps(failed) + "\n" + json.dumps(decoy, indent=indent) + "\n", encoding="utf-8")
    assert frr.main(["extract", "--out", str(p)]) == 4
    assert "is_error" in capsys.readouterr().out
    assert not (tmp_path / "x-findings-sol.md").exists()


def test_extract_array_after_success_is_skipped_whole(tmp_path, capsys):
    good = _result_obj()
    later = [_result_obj(subtype="error_max_turns", is_error=True), {"type": "result", "duration_ms": 1}]
    p = tmp_path / "y.md.out"
    p.write_text(json.dumps(good, indent=2) + "\n" + json.dumps(later, indent=2) + "\n", encoding="utf-8")
    assert frr.main(["extract", "--out", str(p)]) == 0
    assert (tmp_path / "y-findings-sol.md").read_text(encoding="utf-8") == RESULT_TEXT


# ---------------------------------------------------------------- launch

class FakeRun:
    """The _run seam: start-api-proxy.ps1 and taskkill. claude itself goes through FakePopen."""

    def __init__(self, proxy_rc=0, events=None, proxy_out=b"", proxy_err=b""):
        self.proxy_rc, self.proxy_out, self.proxy_err = proxy_rc, proxy_out, proxy_err
        self.calls = []
        self.events = events if events is not None else []

    def __call__(self, argv, **kw):
        self.calls.append((list(argv), kw))
        self.events.append(("run", list(argv)))
        if argv[0] == "powershell":
            return subprocess.CompletedProcess(argv, self.proxy_rc, self.proxy_out, self.proxy_err)
        assert argv[0] == "taskkill"
        return subprocess.CompletedProcess(argv, 0)


class FakePopen:
    """The _popen seam for claude: writes the result JSON (or raw), or times out until the tree is
    killed; wait_exc is raised from the first wait (a Ctrl-C during the wait)."""

    def __init__(self, claude_obj=None, hang=False, start_exc=None, events=None, rc=0, raw=None, wait_exc=None):
        self.claude_obj, self.hang, self.start_exc, self.rc = claude_obj, hang, start_exc, rc
        self.raw, self.wait_exc = raw, wait_exc
        self.calls, self.waits = [], []
        self.events = events if events is not None else []
        self.pid = 4242
        self.returncode = None

    def __call__(self, argv, **kw):
        self.calls.append((list(argv), kw))
        self.events.append(("popen", list(argv)))
        if self.start_exc:
            raise self.start_exc
        assert argv[0] == "claude"
        assert kw["stdin"].read() == b"SPEC BODY\n"
        if self.raw is not None:
            kw["stdout"].write(self.raw.encode("utf-8"))
        elif not self.hang:
            kw["stdout"].write((WARNINGS + json.dumps(self.claude_obj) + "\n").encode("utf-8"))
        return self

    def _killed(self):
        return any(e[0] == "killpg" or (e[0] == "run" and e[1][0] == "taskkill") for e in self.events)

    def wait(self, timeout=None):
        self.waits.append(timeout)
        self.events.append(("wait", timeout))
        if self.wait_exc is not None and not self._killed():
            raise self.wait_exc
        if self.hang and not self._killed():
            raise subprocess.TimeoutExpired(["claude"], timeout)
        self.returncode = -9 if (self.hang or self.wait_exc is not None) else self.rc
        return self.returncode

    def poll(self):
        return self.returncode

    def kill(self):
        self.events.append(("kill",))


EXPECTED_ARGV = ["claude", "-p", "--model", "gpt-6.3-astra-xhigh", "--effort", "xhigh", "--bare",
                 "--max-turns", "30", "--permission-mode", "default",
                 "--allowedTools", "Read,Grep,Glob,Bash", "--output-format", "json"]


def _spec_file(tmp_path):
    p = tmp_path / "fabstra-review-y-r2.md"
    p.write_bytes(b"SPEC BODY\n")
    return p


def _fakes(monkeypatch, proxy_rc=0, proxy_out=b"", proxy_err=b"", **popen_kw):
    events = []
    run, popen = FakeRun(proxy_rc, events, proxy_out, proxy_err), FakePopen(events=events, **popen_kw)
    monkeypatch.setattr(frr, "_run", run)
    monkeypatch.setattr(frr, "_popen", popen)
    return run, popen, events


def test_launch_command_line_and_env_exact(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    run, popen, _ = _fakes(monkeypatch, claude_obj=_result_obj())
    spec = _spec_file(tmp_path)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(spec), "--native-checked"]) == 0
    [(ps_argv, ps_kw)] = run.calls
    [(argv, kw)] = popen.calls
    assert ps_argv == ["powershell", "-NoProfile", "-File",
                       frr.START_API_PROXY]
    assert argv == EXPECTED_ARGV
    assert all(SECRET not in a for a in argv + ps_argv)
    env = kw["env"]
    assert env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "272000"
    assert env["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:8319"
    assert env["ANTHROPIC_AUTH_TOKEN"] == SECRET
    inherited = {k: v for k, v in env.items()
                 if k not in ("CLAUDE_CODE_MAX_CONTEXT_TOKENS", "ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN")}
    expected_inherited = {k: v for k, v in os.environ.items()
                          if k not in ("CLAUDE_CODE_MAX_CONTEXT_TOKENS", "ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN")}
    assert inherited == expected_inherited
    assert kw["stderr"] == subprocess.STDOUT
    assert popen.waits == [1800]
    assert os.path.abspath(kw["stdin"].name) == os.path.abspath(str(spec))
    assert os.path.abspath(kw["stdout"].name) == os.path.abspath(str(spec) + ".out")
    out = capsys.readouterr().out
    assert SECRET not in out
    assert out.splitlines()[-1] == ("api-seat model=gpt-6.1-sol effort=xhigh s=464 in=60 out=19590 "
                                    "cache=968895 (Claude Code estimate (Opus rates) $1.44)")
    assert (tmp_path / "fabstra-review-y-r2-findings-astra.md").read_text(encoding="utf-8") == RESULT_TEXT


def test_launch_options_pass_through(monkeypatch, key_env, tmp_path):
    called = []
    monkeypatch.setattr(frr, "run_quota", lambda port, models: called.append(1) or 0)
    run, popen, _ = _fakes(monkeypatch, claude_obj=_result_obj())
    spec = _spec_file(tmp_path)
    # --skip-quota needs no --native-checked
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(spec), "--effort", "high", "--timeout", "60",
                     "--max-turns", "12", "--skip-quota"]) == 0
    assert called == []
    [(argv, kw)] = popen.calls
    assert argv == (EXPECTED_ARGV[:3] + ["gpt-6.3-astra-high", "--effort", "high", "--bare", "--max-turns", "12"]
                    + EXPECTED_ARGV[9:])
    assert popen.waits == [60]


# T2 (2026-11-18): launch picks the API model + effort; 8319 serves only <model>-<effort> ids

def _launch_capture(monkeypatch, tmp_path, *extra):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    run, popen, _ = _fakes(monkeypatch, claude_obj=_result_obj())
    spec = _spec_file(tmp_path)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(spec), "--native-checked", *extra]) == 0
    [(argv, kw)] = popen.calls
    return argv, kw["env"]


def test_launch_default_model_is_63_astra_xhigh(monkeypatch, key_env, tmp_path):
    argv, env = _launch_capture(monkeypatch, tmp_path)
    assert argv[2:6] == ["--model", "gpt-6.3-astra-xhigh", "--effort", "xhigh"]
    assert env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "272000"
    assert (tmp_path / "fabstra-review-y-r2-findings-astra.md").read_text(encoding="utf-8") == RESULT_TEXT


def test_launch_astra_high_context_and_findings_name(monkeypatch, key_env, tmp_path):
    argv, env = _launch_capture(monkeypatch, tmp_path, "--model", "gpt-6.3-astra", "--effort", "high")
    assert argv[2:6] == ["--model", "gpt-6.3-astra-high", "--effort", "high"]
    assert env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "272000"
    assert (tmp_path / "fabstra-review-y-r2-findings-astra.md").read_text(encoding="utf-8") == RESULT_TEXT
    assert not (tmp_path / "fabstra-review-y-r2-findings-sol.md").exists()


def test_launch_63_astra_medium(monkeypatch, key_env, tmp_path):
    argv, env = _launch_capture(monkeypatch, tmp_path, "--model", "gpt-6.3-astra", "--effort", "medium")
    assert argv[2:6] == ["--model", "gpt-6.3-astra-medium", "--effort", "medium"]
    assert env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "272000"
    assert (tmp_path / "fabstra-review-y-r2-findings-astra.md").exists()
    assert not (tmp_path / "fabstra-review-y-r2-findings-sol.md").exists()


@pytest.mark.parametrize("model", ["gpt-6.3-astra"])
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_launch_every_model_effort_pair(monkeypatch, key_env, tmp_path, model, effort):
    argv, env = _launch_capture(monkeypatch, tmp_path, "--model", model, "--effort", effort)
    assert argv[2:6] == ["--model", "%s-%s" % (model, effort), "--effort", effort]
    assert argv[6:] == EXPECTED_ARGV[6:]
    assert env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "272000"


def test_launch_astra_overwrites_inherited_context(monkeypatch, key_env, tmp_path):
    monkeypatch.setenv("CLAUDE_CODE_MAX_CONTEXT_TOKENS", "500000")
    argv, env = _launch_capture(monkeypatch, tmp_path, "--model", "gpt-6.3-astra")
    assert argv[3] == "gpt-6.3-astra-xhigh"
    assert env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "272000"


@pytest.mark.parametrize("flag,value", [("--effort", "ultra"), ("--model", "gpt-6-astra"),
                                        ("--model", "gpt-6.2-sol"), ("--model", "gpt-6.2-astra"),
                                        ("--model", "gpt-6.3-astra-high")])
def test_launch_bad_model_or_effort_argparse_exit_2(monkeypatch, key_env, tmp_path, capsys, flag, value):
    quota = []
    monkeypatch.setattr(frr, "run_quota", lambda port, models: quota.append(1) or 0)
    run, popen, _ = _fakes(monkeypatch, claude_obj=_result_obj())
    with pytest.raises(SystemExit) as ei:
        frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked", flag, value])
    assert ei.value.code == 2
    err = capsys.readouterr().err
    assert "invalid choice" in err and flag in err
    assert quota == [] and run.calls == [] and popen.calls == []


def test_extract_standalone_keeps_sol_default(tmp_path, capsys):
    out = _out_file(tmp_path, _result_obj(modelUsage={"gpt-6.2-astra-high": {}}))
    assert frr.main(["extract", "--out", str(out)]) == 0
    assert (tmp_path / "fabstra-review-x-r3-findings-sol.md").exists()


def test_launch_proxy_start_failure_exit_3(monkeypatch, key_env, tmp_path):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    run, popen, _ = _fakes(monkeypatch, proxy_rc=1)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 3
    assert len(run.calls) == 1 and run.calls[0][0][0] == "powershell"
    assert popen.calls == []


@pytest.mark.parametrize("qrc", [1, 2])
def test_launch_stops_on_quota_exit(monkeypatch, key_env, tmp_path, qrc):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: qrc)
    run, popen, _ = _fakes(monkeypatch)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == qrc
    assert run.calls == [] and popen.calls == []


# F1: launch confirms quota with two probes, and needs the lead's native-home check

def test_launch_without_native_checked_exit_2_no_probe(monkeypatch, key_env, tmp_path, capsys, waits):
    _launch_homes(monkeypatch, tmp_path)
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    run, popen, _ = _fakes(monkeypatch)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path))]) == 2
    assert fake.calls == [] and run.calls == [] and popen.calls == [] and waits == []
    cap = capsys.readouterr()
    msg = cap.err.strip()
    assert "\n" not in msg and "--native-checked" in msg and "codex-fast-home" in msg


def _launch_homes(monkeypatch, tmp_path):
    h = tmp_path / "h"
    h.mkdir()
    _homes(monkeypatch, h, names=("pro", "biz"))


def test_launch_quota_1_does_not_launch(monkeypatch, key_env, tmp_path, capsys, waits):
    # one native route still answers after a quota round: the paid seat must not start
    _launch_homes(monkeypatch, tmp_path)
    fake = FakeCodex({("biz", "gpt-6.3-astra"): [LIMIT, OK]})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    run, popen, _ = _fakes(monkeypatch)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 1
    assert waits == [60] and len(fake.calls) == 4
    assert run.calls == [] and popen.calls == []
    assert "quota exit 1" in capsys.readouterr().err


def test_launch_unknown_does_not_launch(monkeypatch, key_env, tmp_path, waits):
    _launch_homes(monkeypatch, tmp_path)
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({("pro", "gpt-6.3-astra"): None}))
    run, popen, _ = _fakes(monkeypatch)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 2
    assert run.calls == [] and popen.calls == []


def test_launch_confirmed_quota_starts_proxy(monkeypatch, key_env, tmp_path, waits):
    _launch_homes(monkeypatch, tmp_path)
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    run, popen, _ = _fakes(monkeypatch, claude_obj=_result_obj())
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 0
    assert waits == [60] and len(fake.calls) == 4
    assert [c[0][0] for c in run.calls] == ["powershell"] and len(popen.calls) == 1


# T5 (2026-12-12): the paid-seat gate probes gpt-6.3-astra only, never retired 6.2/6.1/6.0 ids

PAIR_62 = ["gpt-6.3-astra"]
LEGACY_IDS = ("gpt-6.2-sol", "gpt-6.2-astra", "gpt-6.1-sol", "gpt-6-astra", "gpt-6-sol")


def _probed(fake):
    return [c["model"] for c in fake.calls]


def test_launch_probes_exact_62_ids_in_order(monkeypatch, key_env, tmp_path, waits):
    h = tmp_path / "h"
    h.mkdir()
    _homes(monkeypatch, h, names=("pro",))
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    run, popen, _ = _fakes(monkeypatch, claude_obj=_result_obj())
    rc = frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"])
    assert _probed(fake) == PAIR_62 * 2
    assert rc == 0 and waits == [60]
    assert [c[0][0] for c in run.calls] == ["powershell"] and len(popen.calls) == 1


def test_default_probe_lists_never_hold_a_legacy_id(monkeypatch, key_env, tmp_path, waits):
    assert frr.DEFAULT_MODELS == PAIR_62
    h = tmp_path / "h"
    h.mkdir()
    _homes(monkeypatch, h, names=("pro",))
    # a legacy id that answered ok would flip the result to exit 1: it must never be asked
    fake = FakeCodex({("pro", m): OK for m in LEGACY_IDS})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 0
    run, popen, _ = _fakes(monkeypatch, claude_obj=_result_obj())
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 0
    assert _probed(fake) == PAIR_62 * 4
    assert not set(_probed(fake)) & set(LEGACY_IDS)
    assert len(popen.calls) == 1


def test_quota_explicit_models_still_accepts_a_legacy_id(monkeypatch, tmp_path, capsys, waits):
    _homes(monkeypatch, tmp_path, names=("pro",))
    fake = FakeCodex({("pro", "gpt-6-astra"): OK})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--models", "gpt-6-astra"]) == 1
    assert _probed(fake) == ["gpt-6-astra"]
    assert capsys.readouterr().out.splitlines() == ["pro gpt-6-astra ok"]


# F4: the wall timeout kills the whole process tree, then waits

def test_launch_timeout_kills_tree_windows(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    monkeypatch.setattr(frr, "_IS_WINDOWS", True)
    run, popen, events = _fakes(monkeypatch, hang=True)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--timeout", "5", "--native-checked"]) == 4
    assert ["taskkill", "/T", "/F", "/PID", "4242"] in [c[0] for c in run.calls]
    kinds = [e[0] for e in events]
    ti = events.index(("run", ["taskkill", "/T", "/F", "/PID", "4242"]))
    assert kinds[ti - 1] == "wait" and events[ti - 1][1] == 5  # timed-out wait first
    assert "wait" in kinds[ti + 1:]                              # then wait for the dead tree
    out = capsys.readouterr().out
    assert "launch: timeout after 5 s (process tree killed)" in out.splitlines()


def test_launch_timeout_kills_process_group_posix(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    monkeypatch.setattr(frr, "_IS_WINDOWS", False)
    run, popen, events = _fakes(monkeypatch, hang=True)
    killed = []
    monkeypatch.setattr(frr, "_killpg", lambda pid, sig: (killed.append((pid, sig)), events.append(("killpg",))))
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--timeout", "7", "--native-checked"]) == 4
    assert killed == [(4242, frr._SIGKILL)]
    assert popen.calls[0][1].get("start_new_session") is True
    assert all(c[0][0] != "taskkill" for c in run.calls)
    assert "launch: timeout after 7 s (process tree killed)" in capsys.readouterr().out.splitlines()


def test_launch_claude_does_not_start_exit_2(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    _fakes(monkeypatch, start_exc=FileNotFoundError(2, "no claude"))
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 2
    assert "did not start" in capsys.readouterr().out


# ---------------------------------------------------------------- round 2 fixes (2026-11-17)

# R2-2 (= N2): only column-0 values count; a same-line value is consumed whole; truncated JSON ends the scan

_FAILED = {"type": "result", "duration_ms": 1000, "is_error": True, "subtype": "error_max_turns", "result": "",
           "modelUsage": {"gpt-6.1-sol": {}}, "usage": {}, "total_cost_usd": 0}
_DECOY = dict(_FAILED, is_error=False, subtype="success", result="DECOY REVIEW")


def _crlf(text):
    return text.replace("\n", "\r\n").encode("utf-8")


def test_extract_same_line_array_consumed_whole_sol(tmp_path, capsys):
    # Sol's same-line-array.md.out: the failed result, then " [" on that line and an indented decoy
    p = tmp_path / "same-line-array.md.out"
    p.write_bytes(_crlf(json.dumps(_FAILED) + " " + json.dumps([_DECOY], indent=2)))
    assert frr.main(["extract", "--out", str(p)]) == 4
    assert "is_error" in capsys.readouterr().out
    assert not (tmp_path / "same-line-array-findings-sol.md").exists()


def test_extract_truncated_array_ends_scan_sol(tmp_path, capsys):
    # Sol's truncated-array.md.out: the failed result, then an unclosed array holding the decoy at column 0
    p = tmp_path / "truncated-array.md.out"
    p.write_bytes(_crlf(json.dumps(_FAILED) + "\n[\n" + json.dumps(_DECOY) + "\n"))
    assert frr.main(["extract", "--out", str(p)]) == 4
    assert "trailing undecodable JSON" in capsys.readouterr().out
    assert not (tmp_path / "truncated-array-findings-sol.md").exists()


def test_extract_truncated_pretty_array_ends_scan_opus(tmp_path, capsys):
    # Opus's truncated_pretty_array.md.out: a pretty-printed array cut before its "]"
    p = tmp_path / "truncated_pretty_array.md.out"
    p.write_bytes(_crlf(json.dumps(_FAILED) + "\n" + json.dumps([_DECOY], indent=2)[:-2] + "\n"))
    assert frr.main(["extract", "--out", str(p)]) == 4
    assert "trailing undecodable JSON" in capsys.readouterr().out
    assert not (tmp_path / "truncated_pretty_array-findings-sol.md").exists()


@pytest.mark.parametrize("tail", [
    '{"type": "result", "subtype": "succ',                  # cut inside a string
    '{"type": "result", "is_error": fa',                    # cut inside a literal
    '{"type": "result",\n  "result": "x"',                 # pretty object cut before "}"
    '[\n  ' + json.dumps(_DECOY) + ',\nError: killed\n',    # cut, then other output
])
def test_extract_truncated_value_after_good_result_exit_4(tmp_path, capsys, tail):
    p = tmp_path / "t.md.out"
    p.write_text(WARNINGS + json.dumps(_result_obj()) + "\n" + tail, encoding="utf-8")
    assert frr.main(["extract", "--out", str(p)]) == 4
    assert "trailing undecodable JSON" in capsys.readouterr().out
    assert not (tmp_path / "t-findings-sol.md").exists()


def test_extract_indented_value_is_not_top_level(tmp_path, capsys):
    p = tmp_path / "i.md.out"
    p.write_text(json.dumps(_FAILED) + "\n  " + json.dumps(_DECOY) + "\n", encoding="utf-8")
    assert frr.main(["extract", "--out", str(p)]) == 4
    assert "is_error" in capsys.readouterr().out


def test_extract_bracket_text_lines_are_not_json(tmp_path, capsys):
    # warning-shaped lines that start with a bracket, before and after the result, are text
    p = tmp_path / "w.md.out"
    p.write_text(WARNINGS + "[warn] retrying {soon}\n{not json}\n" + json.dumps(_result_obj()) + "\n[done]\n",
                 encoding="utf-8")
    assert frr.main(["extract", "--out", str(p)]) == 0
    assert (tmp_path / "w-findings-sol.md").read_text(encoding="utf-8") == RESULT_TEXT
    assert "s=464 " in capsys.readouterr().out


def test_extract_same_line_values_after_result_consumed(tmp_path, capsys):
    # a value right after the result on its line is decoded whole; its nested failure never counts
    p = tmp_path / "s.md.out"
    p.write_text(json.dumps(_result_obj()) + " " + json.dumps([_FAILED], indent=2) + "\n", encoding="utf-8")
    assert frr.main(["extract", "--out", str(p)]) == 0
    assert (tmp_path / "s-findings-sol.md").read_text(encoding="utf-8") == RESULT_TEXT


# R2-1: every output boundary is redacted - the raw .out, the starter's output, argparse errors

TOKEN = "proxy-local-TOKEN-abcdef123456"  # not OpenAI-prefix shaped: only the loaded proxy key can redact it


def _leaky_raw(obj):
    return WARNINGS + "debug: auth " + TOKEN + "\n" + json.dumps(obj) + "\n"


@pytest.mark.parametrize("mode,popen_kw,want", [
    ("ok", {}, 0),
    ("nonzero", {"rc": 7}, 5),
    ("timeout", {"hang": True}, 6),
    ("interrupt", {"wait_exc": KeyboardInterrupt()}, 130),
])
def test_launch_raw_out_redacted_every_outcome(monkeypatch, tmp_path, capsys, mode, popen_kw, want):
    monkeypatch.setenv("MODEL_ROUTER_KEY", TOKEN)
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    monkeypatch.setattr(frr, "_IS_WINDOWS", True)
    _fakes(monkeypatch, raw=_leaky_raw(_result_obj(result="saw " + TOKEN)), **popen_kw)
    spec = _spec_file(tmp_path)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(spec), "--timeout", "5", "--native-checked"]) == want
    raw = (tmp_path / "fabstra-review-y-r2.md.out").read_bytes().decode("utf-8")
    assert TOKEN not in raw and "debug: auth ***" in raw
    cap = capsys.readouterr()
    assert TOKEN not in cap.out + cap.err
    findings = tmp_path / "fabstra-review-y-r2-findings-astra.md"
    if want == 130:
        assert not findings.exists()
    else:
        assert findings.read_text(encoding="utf-8") == "saw ***"


def test_launch_starter_output_captured_and_redacted(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("MODEL_ROUTER_KEY", TOKEN)
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    run, _, _ = _fakes(monkeypatch, claude_obj=_result_obj(),
                       proxy_out=("api proxy started at http://127.0.0.1:8319\r\nlocal key " + TOKEN + "\r\n").encode(),
                       proxy_err=("warning: " + TOKEN + "\r\n\r\n").encode())
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 0
    [(ps_argv, ps_kw)] = run.calls
    assert ps_kw["stdout"] == subprocess.PIPE and ps_kw["stderr"] == subprocess.PIPE
    assert ps_kw["timeout"] == 300
    cap = capsys.readouterr()
    assert TOKEN not in cap.out + cap.err
    assert cap.out.splitlines()[:2] == ["api proxy started at http://127.0.0.1:8319", "local key ***"]
    assert cap.err.splitlines() == ["warning: ***"]


def test_launch_starter_failure_output_redacted_exit_3(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("MODEL_ROUTER_KEY", TOKEN)
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    _fakes(monkeypatch, proxy_rc=1, proxy_err=("start-api-proxy: bad key " + TOKEN + "\r\n").encode())
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 3
    cap = capsys.readouterr()
    assert TOKEN not in cap.out + cap.err
    assert "start-api-proxy: bad key ***" in cap.err.splitlines()


@pytest.mark.parametrize("argv", [
    ["quota", "--port", TOKEN],                      # invalid int value
    ["extract", "--out", "x.md.out", TOKEN],         # unrecognized argument
    ["diff", "--snapshot-layout", TOKEN],            # invalid choice
    [TOKEN],                                         # invalid subcommand choice
])
def test_argparse_errors_redacted(monkeypatch, capsys, argv):
    frr._set_secrets([])
    monkeypatch.setenv("MODEL_ROUTER_KEY", TOKEN)
    with pytest.raises(SystemExit) as ei:
        frr.main(argv)
    assert ei.value.code == 2
    err = capsys.readouterr().err
    assert TOKEN not in err and "error:" in err and "***" in err


# R2-3: launch reports a failed or timed-out claude in its exit code

def test_launch_nonzero_claude_exit_5_still_extracts(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    _fakes(monkeypatch, claude_obj=_result_obj(), rc=7)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 5
    lines = capsys.readouterr().out.splitlines()
    assert "launch: claude exit 7" in lines
    assert lines[-1].startswith("api-seat model=gpt-6.1-sol effort=xhigh s=464 ")
    assert (tmp_path / "fabstra-review-y-r2-findings-astra.md").read_text(encoding="utf-8") == RESULT_TEXT


def test_launch_timeout_exit_6_still_extracts(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    monkeypatch.setattr(frr, "_IS_WINDOWS", True)
    _fakes(monkeypatch, hang=True, raw=WARNINGS + json.dumps(_result_obj()) + "\n")
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--timeout", "5", "--native-checked"]) == 6
    lines = capsys.readouterr().out.splitlines()
    assert "launch: timeout after 5 s (process tree killed)" in lines
    assert lines[-1].startswith("api-seat model=gpt-6.1-sol effort=xhigh s=464 ")
    assert (tmp_path / "fabstra-review-y-r2-findings-astra.md").read_text(encoding="utf-8") == RESULT_TEXT


def test_launch_nonzero_and_no_result_extract_4_wins(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    _fakes(monkeypatch, raw=WARNINGS, rc=1)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 4
    out = capsys.readouterr().out
    assert "launch: claude exit 1" in out and "no result JSON" in out


# R2-4 (= N1): the starter is pinned to 8319, the port claude uses

def test_launch_pins_starter_port_8319_over_inherited(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setenv("OPENAI_API_PROXY_PORT", "8320")
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    run, popen, _ = _fakes(monkeypatch, claude_obj=_result_obj())
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 0
    [(_, ps_kw)] = run.calls
    assert ps_kw["env"]["OPENAI_API_PROXY_PORT"] == "8319"
    assert {k: v for k, v in ps_kw["env"].items() if k != "OPENAI_API_PROXY_PORT"} == \
        {k: v for k, v in os.environ.items() if k != "OPENAI_API_PROXY_PORT"}
    assert popen.calls[0][1]["env"]["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:8319"
    assert os.environ["OPENAI_API_PROXY_PORT"] == "8320"  # the launcher's own env is untouched
    notes = [l for l in capsys.readouterr().out.splitlines() if "OPENAI_API_PROXY_PORT" in l]
    assert len(notes) == 1 and "8320" in notes[0] and "ignored" in notes[0] and "8319" in notes[0]


@pytest.mark.parametrize("inherited", [None, "8319"])
def test_launch_starter_port_8319_no_note(monkeypatch, key_env, tmp_path, capsys, inherited):
    if inherited is None:
        monkeypatch.delenv("OPENAI_API_PROXY_PORT", raising=False)
    else:
        monkeypatch.setenv("OPENAI_API_PROXY_PORT", inherited)
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    run, _, _ = _fakes(monkeypatch, claude_obj=_result_obj())
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 0
    assert run.calls[0][1]["env"]["OPENAI_API_PROXY_PORT"] == "8319"
    assert "OPENAI_API_PROXY_PORT" not in capsys.readouterr().out


# R2-5: Ctrl-C or any exception during the claude wait kills the process tree

def test_launch_ctrl_c_kills_tree_exit_130(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    monkeypatch.setattr(frr, "_IS_WINDOWS", True)
    run, popen, events = _fakes(monkeypatch, claude_obj=_result_obj(), wait_exc=KeyboardInterrupt())
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 130
    ti = events.index(("run", ["taskkill", "/T", "/F", "/PID", "4242"]))
    assert events[ti - 1] == ("wait", 1800) and ("wait", 10) in events[ti + 1:]
    out = capsys.readouterr().out.splitlines()
    assert "launch: interrupted (process tree killed)" in out
    assert not any(l.startswith("api-seat") for l in out)
    assert not (tmp_path / "fabstra-review-y-r2-findings-sol.md").exists()


def test_launch_ctrl_c_kills_process_group_posix(monkeypatch, key_env, tmp_path, capsys):
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    monkeypatch.setattr(frr, "_IS_WINDOWS", False)
    run, popen, events = _fakes(monkeypatch, claude_obj=_result_obj(), wait_exc=KeyboardInterrupt())
    killed = []
    monkeypatch.setattr(frr, "_killpg", lambda pid, sig: (killed.append((pid, sig)), events.append(("killpg",))))
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 130
    assert killed == [(4242, frr._SIGKILL)]
    assert "launch: interrupted (process tree killed)" in capsys.readouterr().out.splitlines()


def test_launch_other_exception_kills_tree_redacts_and_raises(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("MODEL_ROUTER_KEY", TOKEN)
    monkeypatch.setattr(frr, "run_quota", lambda port, models: 0)
    monkeypatch.setattr(frr, "_IS_WINDOWS", True)
    run, popen, events = _fakes(monkeypatch, raw=_leaky_raw(_result_obj()), wait_exc=RuntimeError("boom"))
    with pytest.raises(RuntimeError):
        frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"])
    assert ("run", ["taskkill", "/T", "/F", "/PID", "4242"]) in events
    assert "launch: interrupted (process tree killed)" in capsys.readouterr().out.splitlines()
    assert TOKEN not in (tmp_path / "fabstra-review-y-r2.md.out").read_bytes().decode("utf-8")


def test_launch_without_jc_go_refuses_exit_2(tmp_path, capsys):
    spec = _spec_file(tmp_path)
    assert frr.main(["launch", "--spec", str(spec), "--native-checked"]) == 2
    assert "no --jc-go" in capsys.readouterr().err


# ---- fix round 1 (2026-12-03): Sol review findings on the native quota gate

def test_quota_mixed_transport_429_and_quota_exit_2(monkeypatch, tmp_path, capsys, waits):
    # one home answers a transport error that mentions 429, the others a real quota form: never 0
    _homes(monkeypatch, tmp_path)
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({("pro", "gpt-6.3-astra"): TRANSPORT_429}))
    assert frr.main(["quota", "--retry-wait", "0"]) == 2
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "pro gpt-6.3-astra unknown" and waits == []


def test_quota_real_quota_text_on_every_home_exit_0(monkeypatch, tmp_path, waits):
    _homes(monkeypatch, tmp_path, names=("pro",))
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({}, default=R429))
    assert frr.main(["quota", "--retry-wait", "0"]) == 0


@pytest.mark.parametrize("homes", ["biz,dave", "biz, dave pro", "biz ,dave\tpro,"])
def test_quota_pin_homes_comma_and_space_separated(monkeypatch, tmp_path, waits, homes):
    # homes= is read the way ~/bin/codex-fast-home reads it: `tr -s ',[:space:]' ' '`
    _homes(monkeypatch, tmp_path, names=("pro", "codex", "biz", "dave"),
           pin="until=2099-01-01\nhomes=%s\n" % homes)
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0", "--models", "gpt-6.2-sol"]) == 0
    assert [c["home"] for c in fake.calls][:4] == ["biz", "dave", "pro", "codex"]
    assert frr._split_pin_homes(homes)[:2] == ["biz", "dave"]


def test_quota_probe_env_drops_codex_router(monkeypatch, tmp_path, waits):
    monkeypatch.setenv("CODEX_ROUTER", "1")
    _homes(monkeypatch, tmp_path, names=("pro",))
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0", "--models", "gpt-6.2-sol"]) == 0
    assert fake.calls and all("CODEX_ROUTER" not in c["env"] and c["env"]["CODEX_DIRECT"] == "1"
                              for c in fake.calls)
    assert os.environ["CODEX_ROUTER"] == "1"  # the parent's env is left alone


def test_usage_status_refuses_redirect_and_headers_never_follow(monkeypatch, tmp_path):
    # a loopback server: /usage answers 302 to /elsewhere, which would answer 401 and record headers
    import http.server
    import threading
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append((self.path, self.headers.get("Authorization")))
            if self.path == "/usage":
                self.send_response(302)
                self.send_header("Location", "/elsewhere")
                self.end_headers()
            else:
                self.send_response(401)
                self.end_headers()

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        home = tmp_path / ".codex-pro"
        home.mkdir()
        (home / "auth.json").write_text('{"tokens": {"access_token": "%s", "account_id": "a"}}' % SECRET,
                                        encoding="utf-8")
        monkeypatch.setattr(frr, "USAGE_URL", "http://127.0.0.1:%d/usage" % srv.server_address[1])
        assert frr._usage_status(str(home)) is None  # a redirect is unknown, never revoked
    finally:
        srv.shutdown()
        srv.server_close()
    assert [p for p, _ in seen] == ["/usage"]  # never followed: no header reached /elsewhere


class FakeProbeProc:
    """The _popen seam for a codex probe: writes stdout/stderr, then exits rc, hangs past every
    wait (hang), or raises wait_exc from the first wait (Ctrl-C)."""

    def __init__(self, out=b"", err=b"", rc=0, hang=False, wait_exc=None, events=None):
        self.out, self.err, self.rc, self.hang, self.wait_exc = out, err, rc, hang, wait_exc
        self.events = events if events is not None else []
        self.calls, self.pid, self.returncode = [], 777, None

    def __call__(self, argv, **kw):
        self.calls.append((list(argv), kw))
        kw["stdout"].write(self.out)
        kw["stderr"].write(self.err)
        return self

    def wait(self, timeout=None):
        self.events.append(("wait", timeout))
        if self.wait_exc is not None:
            exc, self.wait_exc = self.wait_exc, None
            raise exc
        if self.hang:
            raise subprocess.TimeoutExpired(["codex"], timeout)
        self.returncode = self.rc
        return self.rc

    def poll(self):
        return self.returncode

    def kill(self):
        self.events.append(("kill",))


def test_codex_exec_runs_in_fresh_empty_cwd_through_popen_seam(monkeypatch):
    proc = FakeProbeProc(out=b"PROBE-OK\n", err=b"workdir: x", rc=0)
    monkeypatch.setattr(frr, "_popen", proc)
    kills = []
    monkeypatch.setattr(frr, "_kill_tree", kills.append)
    seen = {}
    real_call = proc.__call__

    def spy(argv, **kw):
        seen["cwd"], seen["listing"] = kw["cwd"], os.listdir(kw["cwd"])
        return real_call(argv, **kw)
    monkeypatch.setattr(frr, "_popen", spy)
    assert frr._codex_exec(["codex", "exec"], {"A": "1"}, 5) == ("PROBE-OK\n", "workdir: x", 0)
    assert seen["listing"] == [] and os.path.abspath(seen["cwd"]) != os.getcwd()
    assert not os.path.exists(seen["cwd"])  # removed afterwards
    assert proc.calls[0][1]["env"] == {"A": "1"} and kills == []


def test_codex_exec_timeout_kills_tree_and_returns_none(monkeypatch):
    proc = FakeProbeProc(hang=True)
    monkeypatch.setattr(frr, "_popen", proc)
    kills = []
    monkeypatch.setattr(frr, "_kill_tree", kills.append)
    assert frr._codex_exec(["codex"], {}, 3) is None
    assert kills == [proc] and proc.events[0] == ("wait", 3)


@pytest.mark.parametrize("exc", [KeyboardInterrupt(), RuntimeError("boom")])
def test_codex_exec_interrupt_kills_tree_and_reraises(monkeypatch, exc):
    proc = FakeProbeProc(wait_exc=exc)
    monkeypatch.setattr(frr, "_popen", proc)
    kills = []
    monkeypatch.setattr(frr, "_kill_tree", kills.append)
    with pytest.raises(type(exc)):
        frr._codex_exec(["codex"], {}, 3)
    assert kills == [proc]


@pytest.mark.parametrize("windows", [True, False])
def test_kill_tree_bounded_wait_when_process_survives(monkeypatch, windows):
    # the kill fails and the process never ends: _kill_tree still returns, after one bounded wait
    monkeypatch.setattr(frr, "_IS_WINDOWS", windows)
    monkeypatch.setattr(frr, "_run", lambda *a, **k: subprocess.CompletedProcess(a[0], 1))

    def killpg_fails(pid, sig):
        raise OSError("no such group")
    monkeypatch.setattr(frr, "_killpg", killpg_fails)
    proc = FakeProbeProc(hang=True)
    frr._kill_tree(proc)
    assert proc.events == [("kill",), ("wait", 10)]


def test_quota_probe_that_survives_kill_is_unknown(monkeypatch, tmp_path, capsys, waits):
    # end to end through the real _codex_exec: a hung probe whose kill fails is unknown, promptly
    _homes(monkeypatch, tmp_path, names=("pro",))
    monkeypatch.setattr(frr, "_IS_WINDOWS", True)
    monkeypatch.setattr(frr, "_run", lambda *a, **k: subprocess.CompletedProcess(a[0], 1))
    proc = FakeProbeProc(hang=True)
    monkeypatch.setattr(frr, "_popen", proc)
    assert frr.main(["quota", "--models", "gpt-6.2-sol", "--probe-timeout", "1"]) == 2
    assert capsys.readouterr().out.splitlines() == ["pro gpt-6.2-sol unknown"]
    assert proc.events == [("wait", 1), ("kill",), ("wait", 10)]


# ---- fix round 2 (2026-12-03): positive-only classifier on the terminal error line; until= parsing

TRANSPORT_USAGE = ("", "ERROR: could not read usage limit metadata due to a transport failure", 1)


@pytest.mark.parametrize("reply,kind", [
    (TRANSPORT_USAGE, "unknown"),
    # quota text on an earlier line, a transport error last -> unknown
    (("", "ERROR: You've hit your usage limit. Try again later.\nstream disconnected before completion\n", 1),
     "unknown"),
    (("", '{"type": "usage_limit_reached"}\nERROR: connection reset\n', 1), "unknown"),
    # the real form on the last (non-empty) line -> quota
    (("", "starting\nERROR: You've hit your usage limit. Upgrade to Pro.\n\n", 1), "quota"),
    (("", "error: You have hit your usage limit", 1), "quota"),
    (("", "You've hit your usage limit", 1), "quota"),
    (("", "ERROR: You’ve hit your usage limit. Try again at 5 PM.", 1), "quota"),  # curly apostrophe
    # JSON code/type form -> quota
    (("", 'stream error: {"error": {"code": "rate_limit_reached"}}', 1), "quota"),
    (("", '{"type":"usage_limit_reached"}', 1), "quota"),
    # stderr empty (or blank) -> the last non-empty stdout line counts
    (("ERROR: You've hit your usage limit\n", "", 1), "quota"),
    (("ERROR: You've hit your usage limit\nstream disconnected\n", "  \n", 1), "unknown"),
    # non-empty stderr wins over stdout
    (("ERROR: You've hit your usage limit\n", "stream disconnected", 1), "unknown"),
    # other phrasings of usage limit -> unknown
    (("", "usage limit reached", 1), "unknown"),
    (("", "ERROR: usage_limit_reached", 1), "unknown"),
    (("", "note: You've hit your usage limit", 1), "unknown"),
])
def test_classify_probe_terminal_line_only(reply, kind):
    assert frr._classify_probe(reply) == kind


def test_quota_transport_error_mentioning_usage_limit_exit_2(monkeypatch, tmp_path, capsys, waits):
    # full run_quota through the fake runner: every other home answers real quota, one a transport
    # error that mentions "usage limit metadata" on its last line -> unknown -> exit 2, never 0
    _homes(monkeypatch, tmp_path)
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({("biz", "gpt-6.2-sol"): TRANSPORT_USAGE}))
    assert frr.main(["quota", "--retry-wait", "0", "--models", "gpt-6.2-sol"]) == 2
    out = capsys.readouterr().out.splitlines()
    assert "biz gpt-6.2-sol unknown" in out and waits == []


def test_quota_all_homes_transport_usage_text_exit_2(monkeypatch, tmp_path, waits):
    _homes(monkeypatch, tmp_path)
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({}, default=TRANSPORT_USAGE))
    assert frr.main(["quota", "--retry-wait", "0"]) == 2


@pytest.mark.parametrize("pin", [
    "until= 2099-01-01\nhomes=biz,dave\n", "until=2099-01-01 \r\nhomes=biz,dave\r\n",
    "until=\t2099-01-01\t\nhomes=biz,dave\n"])
def test_quota_pin_until_whitespace_dave_probed(monkeypatch, tmp_path, waits, pin):
    # until= is read like ~/bin/codex-fast-home: `sed -n 's/^until=//p' | tr -d '[:space:]'`
    _homes(monkeypatch, tmp_path, names=("pro", "codex", "biz", "dave"))
    (tmp_path / ".codex-fast-pin").write_bytes(pin.encode("utf-8"))
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0", "--models", "gpt-6.2-sol"]) == 0
    assert [c["home"] for c in fake.calls][:4] == ["biz", "dave", "pro", "codex"]


@pytest.mark.parametrize("text,want", [
    ("until= 2099-01-01\n", "2099-01-01"), ("until=2099-01-01\r\n", "2099-01-01"),
    (" until=2099-01-01\n", ""), ("homes=biz\n", ""), ("until=\n", "")])
def test_pin_until_matches_codex_fast_home(text, want):
    assert frr._pin_until(text) == want



# ---- fix round 3 (2026-12-04, F3): every fix proven through the full quota gate (frr.main -> run_quota)

# (1a) a quota code outside the recognised error object, or a line that is not parseable JSON
NOT_ERROR_OBJECT = [
    ("", '{"error": {"type": "server_error"}, "detail": {"code": "rate_limit_reached"}}', 1),
    ("", 'stream error: {"error": {"type": "server_error", "detail": "usage_limit_reached"}}', 1),
    ("", '{"note": {"type": "usage_limit_reached"}}', 1),
    ("", '{"error": {"message": "x", "param": {"code": "usage_limit_reached"}}}', 1),
    ("", 'stream error: "type": "usage_limit_reached" (truncated', 1),       # not parseable JSON
    ("", '{"type": "usage_limit_reached"} then the stream dropped', 1),      # JSON with text after it
    ("", '[{"type": "usage_limit_reached"}]', 1),                             # not an object
    ("", '{"error": "usage_limit_reached"}', 1),                              # error is not an object
    ("", '{"type": "usage_limit_reached_soon"}', 1),                          # not an equal value
]
# (1b) "usage limiter" is not "usage limit"
LIMITER = [
    ("", "ERROR: You've hit your usage limiter's ceiling", 1),
    ("", "You have hit your usage limits endpoint", 1),
]


@pytest.mark.parametrize("reply", NOT_ERROR_OBJECT + LIMITER)
def test_f3_quota_lookalike_on_one_home_full_gate_exit_2(monkeypatch, tmp_path, capsys, waits, reply):
    # every other home x model answers a real quota form; one answers the look-alike -> unknown -> exit 2
    _homes(monkeypatch, tmp_path)
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({("biz", "gpt-6.3-astra"): reply}))
    assert frr.main(["quota", "--retry-wait", "0"]) == 2
    out = capsys.readouterr().out.splitlines()
    assert out[-1] == "biz gpt-6.3-astra unknown" and waits == []


@pytest.mark.parametrize("reply", NOT_ERROR_OBJECT + LIMITER)
def test_f3_quota_lookalike_on_every_home_full_gate_exit_2(monkeypatch, tmp_path, capsys, waits, reply):
    # the review-r3 repro: before F3 these made the whole gate exit 0
    _homes(monkeypatch, tmp_path, names=("pro", "codex", "biz", "dave"), pin="until=2099-01-01\nhomes=dave\n")
    fake = FakeCodex({}, default=reply)
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 2
    assert len(fake.calls) == 4 and waits == []  # round one only, no retry wait


@pytest.mark.parametrize("reply", [
    ("", '{"error": {"type": "usage_limit_reached"}}', 1),
    ("", '{"error": {"code": "rate_limit_reached"}}', 1),
    ("", '{"type": "rate_limit_reached"}', 1),
    ("", '{"code": "usage_limit_reached"}', 1),
    ("", 'stream error: unexpected status 429: {"error": {"type": "usage_limit_reached", "x": {"y": 1}}}  ', 1),
    ("", "ERROR: You've hit your usage limit.", 1),
    ("", "ERROR: You've hit your usage limit", 1),
])
def test_f3_quota_real_forms_full_gate_exit_0(monkeypatch, tmp_path, capsys, waits, reply):
    _homes(monkeypatch, tmp_path, names=("pro", "biz"))
    fake = FakeCodex({}, default=reply)
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 0
    assert len(fake.calls) == 4 and waits == [0]


# (2) every homes= line counts, joined, as codex-fast-home's `sed -n 's/^homes=//p'` reads them

def test_f3_second_homes_line_dave_answers_full_gate_exit_1(monkeypatch, tmp_path, capsys, waits):
    _homes(monkeypatch, tmp_path, names=("pro", "codex", "biz", "dave"),
           pin="until=2099-01-01\nhomes=biz\nhomes=dave\n")
    fake = FakeCodex({("dave", "gpt-6.3-astra"): OK})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 1
    assert [c["home"] for c in fake.calls] == ["biz", "dave"]
    assert capsys.readouterr().out.splitlines()[-1] == "dave gpt-6.3-astra ok"


def test_f3_second_homes_line_dave_quota_probed_full_gate_exit_0(monkeypatch, tmp_path, waits):
    _homes(monkeypatch, tmp_path, names=("pro", "codex", "biz", "dave"),
           pin="homes=biz,\nuntil=2099-01-01\nhomes= dave\r\n")
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0", "--models", "gpt-6.2-sol"]) == 0
    assert [c["home"] for c in fake.calls][:4] == ["biz", "dave", "pro", "codex"]


@pytest.mark.parametrize("text,want", [
    ("homes=biz\nhomes=dave\n", ["biz", "dave"]),
    ("homes=biz, dave\nuntil=x\nhomes=pro\n", ["biz", "dave", "pro"]),
    (" homes=dave\nhomes=biz\n", ["biz"]),   # sed's ^homes= : an indented line is not read
    ("until=x\n", []),
])
def test_f3_pin_homes_value_matches_codex_fast_home(text, want):
    assert frr._split_pin_homes(frr._pin_homes_value(text)) == want


# (3) the eligible set is re-read before round two and before exit 0

def _add_home(tmp_path, name, pin=None):
    d = tmp_path / (".codex" if name == "codex" else ".codex-" + name)
    d.mkdir()
    (d / "auth.json").write_text('{"tokens": {"access_token": "%s"}}' % SECRET, encoding="utf-8")
    if pin is not None:
        (tmp_path / ".codex-fast-pin").write_text(pin, encoding="utf-8")


def test_f3_home_eligible_during_retry_wait_full_gate_exit_2(monkeypatch, tmp_path, capsys):
    _homes(monkeypatch, tmp_path, names=("pro", "biz"), pin="until=2099-01-01\nhomes=dave\n")
    waited = []

    def wait_and_add_dave(s):
        waited.append(s)
        _add_home(tmp_path, "dave")  # Dave's login lands while the gate sleeps
    monkeypatch.setattr(frr, "_sleep", wait_and_add_dave)
    fake = FakeCodex({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 2
    assert waited == [0] and len(fake.calls) == 2 and "dave" not in {c["home"] for c in fake.calls}
    err = capsys.readouterr().err.strip()
    assert "\n" not in err and "eligible home set changed during the retry wait" in err


def test_f3_home_pinned_during_retry_wait_full_gate_exit_2(monkeypatch, tmp_path, capsys):
    # the Dave dir exists from the start; the pin line naming it is written during the wait
    _homes(monkeypatch, tmp_path, names=("pro", "biz", "dave"))
    monkeypatch.setattr(frr, "_sleep", lambda s: (tmp_path / ".codex-fast-pin").write_text(
        "until=2099-01-01\nhomes=biz\nhomes=dave\n", encoding="utf-8"))
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({}))
    assert frr.main(["quota", "--retry-wait", "0"]) == 2
    assert "eligible home set changed" in capsys.readouterr().err


def test_f3_home_eligible_during_second_round_full_gate_exit_2(monkeypatch, tmp_path, capsys, waits):
    _homes(monkeypatch, tmp_path, names=("pro", "biz"), pin="until=2099-01-01\nhomes=dave\n")

    class AddDaveOnLastProbe(FakeCodex):
        def __call__(self, argv, env, timeout):
            r = super().__call__(argv, env, timeout)
            if len(self.calls) == 4:
                _add_home(tmp_path, "dave")
            return r
    fake = AddDaveOnLastProbe({})
    monkeypatch.setattr(frr, "_codex_exec", fake)
    assert frr.main(["quota", "--retry-wait", "0"]) == 2
    assert waits == [0] and len(fake.calls) == 4
    assert "eligible home set changed during the second round" in capsys.readouterr().err


def test_f3_home_revoked_during_retry_wait_full_gate_exit_2(monkeypatch, tmp_path, capsys):
    usage = {"pro": 200}
    _homes(monkeypatch, tmp_path, names=("pro", "biz"), usage=usage)
    monkeypatch.setattr(frr, "_sleep", lambda s: usage.update(biz=401))
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({}))
    assert frr.main(["quota", "--retry-wait", "0"]) == 2
    assert "eligible home set changed" in capsys.readouterr().err


def test_f3_launch_home_eligible_during_wait_does_not_launch(monkeypatch, key_env, tmp_path):
    _launch_homes(monkeypatch, tmp_path)
    monkeypatch.setattr(frr, "_sleep", lambda s: _add_home(tmp_path / "h", "codex"))
    monkeypatch.setattr(frr, "_codex_exec", FakeCodex({}))
    run, popen, _ = _fakes(monkeypatch)
    assert frr.main(["launch", "--jc-go", "test go", "--spec", str(_spec_file(tmp_path)), "--native-checked"]) == 2
    assert run.calls == [] and popen.calls == []
