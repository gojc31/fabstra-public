from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from lib import *
def check(j):
    t = pytest_run(HERE / "test_hidden.py", j[1]) | pytest_run(HERE / "test_d.py", j[1]); v = pytest_run(ROOT / "base/tests/test_queue.py", j[1]); v |= pytest_run(ROOT / "feature_tests/test_feature.py", j[1]); return j[0], t, v, scenarios(j[1])
jobs = [("ref", ROOT / "ref")]
for s in SETS: jobs += [(i, mutate(ROOT / "mut" / i, [i], s)) for i in SETS[s]] + [("all-" + s, mutate(ROOT / "mut" / ("all-" + s), list(SETS[s]), s))]
with ThreadPoolExecutor(8) as ex: res = list(ex.map(check, jobs))
ok = True
for n, t, v, sc in res:
    f = [k for k, x in t.items() if not x]; c = Counter(x for x in sc.values() if x)
    ok &= all(v.values()) and ((not f and not c) if n == "ref" else bool(f or c))
    print(f"{n:36} hidden-fail {len(f):2}/{len(t)} chaos {sum(c.values()):4}/{len(sc)} visible-fail {sum(not x for x in v.values())} {dict(c.most_common(2))} {f[:3]}")
print("ORACLE", "OK" if ok else "BROKEN")
