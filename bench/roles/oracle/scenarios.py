"""Seeded random scenarios. `python scenarios.py <N>` prints one JSON result per scenario for the `billing` on PYTHONPATH."""
import json
import random
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

UTC = timezone.utc
PERIODS = ["2026-03", "2026-04", "2026-05", "2026-06"]
ZONES = ["UTC", "Australia/Sydney", "America/New_York", "Asia/Kolkata"]


def iso(t):
    return t.astimezone(UTC).isoformat().replace("+00:00", "Z")


def build(seed):
    r = random.Random(seed)
    plans = {}
    for name in "abcd":
        tiers, top = [], 0
        for _ in range(r.randint(0, 2)):
            top += r.randint(5, 60)
            tiers.append({"up_to": top, "unit_millicents": r.randint(1, 3000)})
        tiers.append({"up_to": None, "unit_millicents": r.randint(0, 1500)})
        plans[name] = {"base_cents": r.choice([0, 999, 1000, 4999, r.randint(1, 9999)]), "tiers": tiers}
    customers = {c: {"tz": r.choice(ZONES), "plan": r.choice(["a", "b", "c", None]), **({"tax_bp": r.choice([0, 825, 1000])} if r.random() < .7 else {})} for c in ("x", "y")}

    def when(lo=0, hi=122):
        return datetime(2026, 3, 1, tzinfo=UTC) + timedelta(minutes=r.randint(lo * 48, hi * 48) * 30)

    changes = [{"customer": r.choice("xy"), "plan": r.choice(["a", "b", "c", "d", None]), "effective_at": iso(when(-10))} for _ in range(r.randint(0, 5))]
    if changes and r.random() < .3:
        changes.append({**r.choice(changes), "plan": r.choice("abcd")})
    events = []
    for i in range(r.randint(3, 16)):
        ts = when()
        row = {"id": f"e{r.randint(0, 99):02d}", "customer": r.choice("xy"), "ts": iso(ts), "qty": r.randint(1, 70)}
        if r.random() < .5:
            row["received_at"] = iso(ts + timedelta(days=r.choice([0, 1, 20, 40, 70])))
        first = next((e for e in events if (e["id"], e["customer"]) == (row["id"], row["customer"])), None)
        if first:  # a duplicate becomes visible no earlier than the row it repeats
            seen = first.get("received_at", first["ts"])
            row["received_at"] = max(seen, row.get("received_at", row["ts"]))
        events.append(row)
    grants = [{"id": f"g{i}", "customer": r.choice("xy"), "cents": r.choice([50, 700, 3000, 9000]), "granted_at": iso(when(-20, 90)),
               "expires_at": None if r.random() < .4 else iso(when(20, 150))} for i in range(r.randint(0, 5))]
    old = []
    if r.random() < .4:
        old.append({"id": "x-2026-03", "customer": "x", "period": "2026-03", "lines": [{"kind": "base", "cents": 500}, {"kind": "usage", "cents": 12}], "total_cents": 512})
    ops, now = [], datetime(2026, 4, 1, tzinfo=UTC)
    for _ in range(r.randint(5, 14)):
        now += timedelta(hours=r.randint(1, 400))
        kind = r.random()
        c, p = r.choice("xy"), r.choice(PERIODS)
        if kind < .68:
            ops.append(["close", c, p, iso(now)])
        elif kind < .9:
            ops.append(["void", f"{c}-{p}" + r.choice(["", "", "-r2"]), iso(now)])
        else:
            ops.append(["backdate", {"customer": c, "plan": r.choice(["a", "b", "d", None]), "effective_at": iso(when())}])
    return dict(plans=plans, customers=customers, changes=changes, events=events, grants=grants, old=old, ops=ops)


def run(s):
    from billing import clock
    from billing.errors import BillingError
    from billing.export import export_csv
    from billing.invoice import close_period, void_invoice
    from billing.store import Store
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for name in ("plans", "customers"):
            (root / f"{name}.json").write_text(json.dumps(s[name]))
        store = Store(root)
        for name, rows in (("plan_changes", s["changes"]), ("events", s["events"]), ("grants", s["grants"]), ("invoices", s["old"])):
            for row in rows:
                store.append(name, row)
        out = []
        try:
            for op in s["ops"]:
                try:
                    if op[0] == "close":
                        out.append(close_period(store, op[1], op[2], clock.parse(op[3])))
                    elif op[0] == "void":
                        out.append(void_invoice(store, op[1], clock.parse(op[2])))
                    else:
                        store.append("plan_changes", op[1])
                except BillingError:
                    out.append("BillingError")
            out.append(export_csv(store))
        except Exception as err:
            out.append(f"crash {type(err).__name__}")
        return out


if __name__ == "__main__":
    print(json.dumps([run(build(seed)) for seed in range(int(sys.argv[1]))]))
