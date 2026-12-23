"""masking.py  Set D: each bug's own test must fail alone and in the full set, and pass once only that bug is fixed. Set C: which pairs hide a bug."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from lib import *
D = list(SETS["D"])
def t(ids, setname="D"):
    p = mutate(ROOT / "mut" / ("m-" + "-".join(i.split("-")[0] for i in ids) or "m-none"), ids, setname)
    shutil.copy(HERE / "test_hidden_helpers.py", p)
    return p
jobs = {"ref": t([]), "all": t(D)} | {("only", i): t([i]) for i in D} | {("minus", i): t([x for x in D if x != i]) for i in D}
C = list(SETS["C"]); g = lambda *k: [i for i in C if i.split("-")[0] in k]
pairs = {k: t(g(*k), "C") for k in ((("C1",), ("C1", "C10"), ("C2",), ("C2", "C5")) if "--pairs" in sys.argv else ())}
with ThreadPoolExecutor(6) as ex:
    r = dict(zip(jobs, ex.map(lambda p: pytest_run(HERE / "test_d.py", p), jobs.values())))
    ch = dict(zip(pairs, ex.map(lambda p: scenarios(p), pairs.values())))
    feat = ex.submit(pytest_run, ROOT / "feature_tests/test_feature.py", jobs["all"]).result()
ok = len(r["ref"]) == len(D) and all(r["ref"].values()) and all(feat.values())
for i in D:
    k = "test_" + i.split("-")[0]
    good = not r["only", i][k] and not r["all"][k] and r["minus", i][k]; ok &= good
    print(f"{i:36} fails alone {not r['only', i][k]}  fails in set {not r['all'][k]}  passes when only it is fixed {r['minus', i][k]}")
for k, s in ch.items(): print("+".join(k), Counter(x for x in s.values() if x))
print("feature tests on all-D", feat); print("SET D", "OK" if ok else "BROKEN")
