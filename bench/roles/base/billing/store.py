import json
from pathlib import Path

from .errors import BillingError


class Store:
    """A directory of JSON and append-only JSONL files.

    customers.json  {id: {"tz": str, "plan": plan id}}
    plans.json      {id: {"base_cents": int, "tiers": [{"up_to": int|null, "unit_millicents": int}]}}
    events.jsonl    {"id", "customer", "ts", "qty"}
    invoices.jsonl  {"id", "customer", "period", "lines", "total_cents"}
    """

    def __init__(self, root):
        self.root = Path(root)

    def _json(self, name):
        path = self.root / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def customer(self, customer_id):
        try:
            return self._json("customers.json")[customer_id]
        except KeyError:
            raise BillingError(f"unknown customer: {customer_id}") from None

    def plan(self, plan_id):
        try:
            return self._json("plans.json")[plan_id]
        except KeyError:
            raise BillingError(f"unknown plan: {plan_id}") from None

    def rows(self, name):
        path = self.root / f"{name}.jsonl"
        if not path.exists():
            return []
        out = []
        lines = path.read_text(encoding="utf-8").split("\n")
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                # A torn row: a crash cut it off, or a later append closed the line after it.
                continue
        return out

    def append(self, name, row):
        path = self.root / f"{name}.jsonl"
        torn = path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n")
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            f.write(("\n" if torn else "") + json.dumps(row) + "\n")
