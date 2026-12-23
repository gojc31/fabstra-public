import json, os, shutil, subprocess, sys, re, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from mutants import SETS
N = 1500

def both(run):
    with ThreadPoolExecutor(2) as ex: return list(ex.map(run, ("up", "down")))

def env(path, order):
    return {**os.environ, "PYTHONPATH": str(path), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "LIST_ORDER": order}

def scenarios(path, n=N):
    """{seed: violation or ""}, in both list orders."""
    a, b = both(lambda o: _scenarios(path, n, o))
    return {k: a[k] or b[k] for k in a}

def _scenarios(path, n, order):
    try:
        r = subprocess.run([sys.executable, str(HERE / "chaos.py"), "0", str(n)], env=env(path, order), cwd=HERE, capture_output=True, text=True, timeout=150)
        return json.loads(r.stdout)
    except Exception as e:
        return {str(i): f"error {type(e).__name__}" for i in range(n)}

def pytest_run(test, path, timeout=300):
    """{test name: passed in both list orders}."""
    a, b = both(lambda o: _pytest_run(test, path, timeout, o))
    return {k: a.get(k, False) and b.get(k, False) for k in a | b}

def _pytest_run(test, path, timeout, order):
    """Runs in a throwaway copy of `path`, so a test that puts its own parent folder on sys.path still tests `path`."""
    test = Path(test)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        t = Path(tmp) / "t"
        shutil.copytree(path, t, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git", "findings", "tests"))
        (t / "findings").mkdir()
        for x in (test.parent.glob("*.py") if test.parent.name == "findings" else [test, *test.parent.glob("test_hidden_helpers.py")]): shutil.copy(x, t / "findings")
        shutil.copy(HERE / "order.py", t / "findings" / "conftest.py")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rA", "--tb=no", "--rootdir", str(t), str(t / "findings" / test.name)],
                           env=env(t, order), cwd=t, capture_output=True, text=True, timeout=timeout)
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
