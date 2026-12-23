"""make.py <kind> <label> [source]   Create one opaque work dir and print the prompt path.
kinds: solo | plan | build <plan label> | review <A|B|build label> | fix <review label>"""
import json, os, shutil, subprocess, sys, tempfile, uuid
from pathlib import Path
R = Path(__file__).resolve().parent
W = Path(os.environ.get("ROLES_WORK") or Path(tempfile.gettempdir()) / "roles-work")   # outside the repo, so a run never sees the oracle or the repo rules
kind, label, src = (sys.argv[1:] + [None])[:3]
Q = label.startswith("q-")                      # task 2 (job queue); otherwise task 1 (billing)
T, PKG = (R / "q", "jobq") if Q else (R, "billing")
sys.path.insert(0, str(T / "oracle"))
from lib import mutate, SETS
REG = R / "results" / "registry.json"
REG.parent.mkdir(exist_ok=True)
reg = json.loads(REG.read_text()) if REG.exists() else {}
assert label not in reg, label
d = W / uuid.uuid4().hex[:8]
def git(*a): subprocess.run(["git", "-C", str(d), "-c", "user.name=dev", "-c", "user.email=dev@local", "-c", "core.autocrlf=false", *a], check=True, capture_output=True)
def commit(m): git("add", "-A"); git("commit", "-qm", m)
ig = shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git")
shutil.copytree(T / "base", d, ignore=ig)
(d / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n")
if kind == "build": (d / "brief.md").unlink()
git("init", "-q"); commit("base")
if kind == "build": shutil.copy(Path(reg[src]["dir"]) / "PLAN.md", d)
if kind == "review":
    s = mutate(T / "mut" / f"tmp-{label}", list(SETS[src]), src) if src in SETS else Path(reg[src]["dir"])
    shutil.copytree(s / PKG, d / PKG, dirs_exist_ok=True, ignore=ig)
    if src in SETS: shutil.copy(T / "feature_tests" / "test_feature.py", d / "tests")
    else: shutil.copytree(s / "tests", d / "tests", dirs_exist_ok=True, ignore=ig)
    commit("implement brief.md")
if kind == "fix":
    b = Path(reg[reg[src]["src"]]["dir"]); shutil.rmtree(d); shutil.copytree(b, d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    shutil.copytree(Path(reg[src]["dir"]) / "findings", d / "findings", ignore=ig)
p = d.with_suffix(".txt")
text = ((R / "prompts" / "common.txt").read_text() + (R / "prompts" / f"{kind}.txt").read_text()).replace("{dir}", d.as_posix())
if Q: text = text.replace(", following docs/CONVENTIONS.md", "").replace(" or docs/CONVENTIONS.md", "").replace(", docs/CONVENTIONS.md", "")
assert not (Q and "CONVENTIONS" in text)
p.write_text(text, newline="\n")
reg[label] = {"kind": kind, "src": src, "dir": d.as_posix()}
REG.write_text(json.dumps(reg, indent=1))
print(label, p.as_posix())
