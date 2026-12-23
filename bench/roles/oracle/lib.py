import json, os, shutil, subprocess, sys, re, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from mutants import SETS
N = 300

def env(path):
    return {**os.environ, "PYTHONPATH": str(path), "PYTHONDONTWRITEBYTECODE": "1"}

def scenarios(path, n=N):
    try:
        r = subprocess.run([sys.executable, str(HERE / "scenarios.py"), str(n)], env=env(path), cwd=HERE, capture_output=True, text=True, timeout=300)
        return json.loads(r.stdout)
    except Exception as e:
        return [f"error {e}"] * n

def pytest_run(test, path, timeout=300):
    """{test name: passed}. Runs in a throwaway copy of `path`, so a test that puts its own parent folder on sys.path still tests `path`."""
    test = Path(test)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        t = Path(tmp) / "t"
        shutil.copytree(path, t, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git", "findings", "tests"))
        (t / "findings").mkdir()
        for x in (test.parent.glob("*.py") if test.parent.name == "findings" else [test]): shutil.copy(x, t / "findings")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rA", "--tb=no", "--rootdir", str(t), str(t / "findings" / test.name)],
                           env=env(t), cwd=t, capture_output=True, text=True, timeout=timeout)
    out = {}
    for m in re.finditer(r"^(PASSED|FAILED|ERROR) (\S+?::\S+|\S+)", r.stdout, re.M):
        out[m[2].split("::", 1)[-1]] = m[1] == "PASSED"
    return out

def mutate(dst, ids, setname):
    if dst.exists(): shutil.rmtree(dst)
    shutil.copytree(ROOT / "ref", dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for i in ids:
        f, old, new = SETS[setname][i]
        p = dst / f; s = p.read_text(encoding="utf-8")
        assert s.count(old) == 1, (i, s.count(old))
        p.write_text(s.replace(old, new), encoding="utf-8", newline="\n")
    return dst
