"""score.py <label>...   Mechanical score of finished work dirs."""
import json, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent
Q = sys.argv[1].startswith("q-"); assert all(l.startswith("q-") == Q for l in sys.argv[1:]), "one task per call"
T = R / "q" if Q else R
sys.path.insert(0, str(T / "oracle"))
from lib import *
reg = json.loads((R / "results" / "registry.json").read_text())
gold = None if Q else json.loads((R / "oracle" / "gold.json").read_text())

def code(d):
    t = pytest_run(T / "oracle" / "test_hidden.py", d)
    if Q: t |= pytest_run(T / "oracle" / "test_d.py", d)
    v = pytest_run(next((T / "base" / "tests").glob("test_*.py")), d)
    sc = scenarios(d)
    return {"hidden": sum(t.values()), "of": len(t), "fails": [k for k, ok in t.items() if not ok], "existing_ok": all(v.values()) and len(v) == (2 if Q else 7),
            "scen_pct": round(100 * (sum(not x for x in sc.values()) / len(sc) if Q else sum(a == b for a, b in zip(sc, gold)) / len(gold)), 1),
            "violations": dict(Counter(x for x in sc.values() if x)) if Q else {}}

def review(d, src):
    f = d / "findings" / "test_findings.py"
    if not f.exists(): return {"findings": 0}
    ref = pytest_run(f, T / "ref")
    out = {"findings": len(ref), "wrong": [k for k, ok in ref.items() if not ok]}
    if src in SETS:
        hits = {}
        for i in SETS[src]:
            for k, ok in pytest_run(f, T / "mut" / i).items():
                if ref.get(k) and not ok: hits.setdefault(i, []).append(k)
        every = pytest_run(f, T / "mut" / f"all-{src}")
        caught = {k for v in hits.values() for k in v}
        out |= {"caught": len(hits), "of": len(SETS[src]), "missed": [i for i in SETS[src] if i not in hits],
                "passes_on_buggy": [k for k, ok in every.items() if ok], "valid_combo_only": [k for k, ok in every.items() if ref.get(k) and not ok and k not in caught]}
    return out

def one(label):
    e = reg[label]; d = Path(e["dir"])
    r = {"label": label, "kind": e["kind"], "src": e["src"]}
    r |= review(d, e["src"]) if e["kind"] == "review" else code(d) if e["kind"] != "plan" else {"plan_words": len((d / "PLAN.md").read_text(encoding="utf-8").split())}
    return r

with ThreadPoolExecutor(4) as ex:
    for r in ex.map(one, sys.argv[1:]):
        print(json.dumps(r))
        with open(R / "results" / "scores.jsonl", "a") as f: f.write(json.dumps(r) + "\n")
