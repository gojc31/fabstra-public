"""Proves the oracle: the reference passes, the old code fails, every planted bug is caught."""
from concurrent.futures import ThreadPoolExecutor
from lib import *

def check(name, path):
    t = pytest_run(HERE / "test_hidden.py", path); v = pytest_run(ROOT / "base" / "tests" / "test_billing.py", path)
    return name, len(t), [k for k, x in t.items() if not x], sum(not x for x in v.values()), scenarios(path)

jobs = [("ref", ROOT / "ref"), ("base", ROOT / "base")]
for s in SETS:
    jobs += [(i, mutate(ROOT / "mut" / i, [i], s)) for i in SETS[s]] + [(f"all-{s}", mutate(ROOT / "mut" / f"all-{s}", list(SETS[s]), s))]
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(lambda j: check(*j), jobs))
gold = res[0][4]
json.dump(gold, open(HERE / "gold.json", "w"))
bad = sum("crash" in str(g) for g in gold)
for name, n, fails, vis, sc in res:
    print(f"{name:42} hidden-fail {len(fails):2}/{n} scen-fail {sum(a != b for a, b in zip(sc, gold)):3} visible-fail {vis}")
ok = not bad and not res[0][2] and all(r[2] for r in res[1:]) and not any(r[3] for r in res)
print("ORACLE", "OK" if ok else "BROKEN")
sys.exit(not ok)
