"""Held-out tests, one per rule in brief.md / CONVENTIONS.md. Expected values worked out by hand."""
import json
from datetime import datetime, timezone

import pytest

from billing import clock
from billing.cli import main
from billing.errors import BillingError
from billing.export import export_csv
from billing.invoice import close_period, find_invoice, void_invoice
from billing.store import Store

FLAT = [{"up_to": None, "unit_millicents": 1000}]
PLANS = {
    "a": {"base_cents": 3100, "tiers": [{"up_to": 100, "unit_millicents": 1000}, {"up_to": None, "unit_millicents": 500}]},
    "b": {"base_cents": 6200, "tiers": [{"up_to": 50, "unit_millicents": 2000}, {"up_to": None, "unit_millicents": 100}]},
    "twin": {"base_cents": 3100, "tiers": FLAT},
    "odd": {"base_cents": 1000, "tiers": FLAT}, "odd2": {"base_cents": 1000, "tiers": FLAT}, "odd3": {"base_cents": 1000, "tiers": FLAT},
    "zero": {"base_cents": 0, "tiers": FLAT},
    "micro": {"base_cents": 0, "tiers": [{"up_to": None, "unit_millicents": 1}]},
    "half": {"base_cents": 0, "tiers": [{"up_to": None, "unit_millicents": 500}]},
}


class World:
    def __init__(self, root):
        self.root = root
        self.customers = {}
        (root / "plans.json").write_text(json.dumps(PLANS))
        self.store = Store(root)
        self.customer("u", "a")

    def customer(self, cid, plan, tz="UTC", **extra):
        self.customers[cid] = {"tz": tz, "plan": plan, **extra}
        (self.root / "customers.json").write_text(json.dumps(self.customers))

    def change(self, plan, at, cid="u"):
        self.store.append("plan_changes", {"customer": cid, "plan": plan, "effective_at": at})

    def event(self, eid, ts, qty, received=None, cid="u"):
        self.store.append("events", {"id": eid, "customer": cid, "ts": ts, "qty": qty, **({"received_at": received} if received else {})})

    def grant(self, gid, cents, granted="2026-01-01T00:00:00Z", expires=None, cid="u"):
        self.store.append("grants", {"id": gid, "customer": cid, "cents": cents, "granted_at": granted, "expires_at": expires})

    def close(self, period, at, cid="u"):
        return close_period(self.store, cid, period, clock.parse(at))

    def void(self, iid, at="2026-12-01T00:00:00Z"):
        return void_invoice(self.store, iid, clock.parse(at))

    def raw(self):
        p = self.root / "invoices.jsonl"
        return p.read_bytes() if p.exists() else b""


@pytest.fixture
def w(tmp_path):
    return World(tmp_path)


def cents(inv, kind):
    return [line["cents"] for line in inv["lines"] if line["kind"] == kind]


# 1. plan changes
def test_split_by_elapsed_time(w):
    w.change("b", "2026-03-11T00:00:00Z")  # 10 of 31 days on a
    inv = w.close("2026-03", "2026-04-01T00:00:00Z")
    assert cents(inv, "base") == [1000, 4200]
    assert inv["lines"][0] == {"kind": "base", "plan": "a", "from": "2026-03-01T00:00:00Z", "to": "2026-03-11T00:00:00Z", "cents": 1000}


def test_same_fee_split_adds_up(w):
    w.customer("u", "odd")
    w.change("odd2", "2026-03-10T07:00:00Z")
    w.change("odd3", "2026-03-20T09:00:00Z")
    assert sum(cents(w.close("2026-03", "2026-04-01T00:00:00Z"), "base")) == 1000


def test_cumulative_rounding_places_the_cent(w):
    w.customer("u", "odd")
    w.change("odd2", "2026-04-11T00:00:00Z")
    w.change("odd3", "2026-04-21T00:00:00Z")  # thirds: 333, 667-333, 1000-667
    assert cents(w.close("2026-04", "2026-05-01T00:00:00Z"), "base") == [333, 334, 333]


def test_dst_month_uses_real_elapsed_time(w):
    w.customer("u", "a", tz="Australia/Sydney")  # April 2026 has 721 hours; clocks go back on the 5th
    w.change("b", "2026-04-15T14:00:00Z")  # local 16 April 00:00: 361 h, then 360 h
    assert cents(w.close("2026-04", "2026-05-01T00:00:00Z"), "base") == [1552, 3096]


def test_split_inside_an_hour(w):
    w.customer("u", "a")
    w.change(None, "2026-03-01T00:44:38.400000Z")  # 1/1000 of March: 3.1 cents
    assert cents(w.close("2026-03", "2026-04-01T00:00:00Z"), "base") == [3]


def test_change_at_period_start_leaves_one_segment(w):
    w.change("b", "2026-03-01T00:00:00Z")
    assert [l["plan"] for l in w.close("2026-03", "2026-04-01T00:00:00Z")["lines"]] == ["b"]


def test_change_at_period_end_belongs_to_next(w):
    w.change("b", "2026-04-01T00:00:00Z")
    assert [l["plan"] for l in w.close("2026-03", "2026-04-01T00:00:00Z")["lines"]] == ["a"]


def test_equal_instant_later_row_wins(w):
    w.change("b", "2026-03-11T00:00:00Z")
    w.change("twin", "2026-03-11T00:00:00Z")
    assert [l["plan"] for l in w.close("2026-03", "2026-04-01T00:00:00Z")["lines"]] == ["a", "twin"]


def test_changes_may_be_out_of_order_in_file(w):
    w.change("twin", "2026-03-21T00:00:00Z")
    w.change("b", "2026-03-11T00:00:00Z")
    assert [l["plan"] for l in w.close("2026-03", "2026-04-01T00:00:00Z")["lines"]] == ["a", "b", "twin"]


def test_change_to_same_plan_is_not_a_segment(w):
    w.change("a", "2026-03-11T00:00:00Z")
    w.event("e", "2026-03-20T00:00:00Z", 1)
    assert len(w.close("2026-03", "2026-04-01T00:00:00Z")["lines"]) == 2


def test_unsubscribed_part_is_free(w):
    w.change(None, "2026-03-11T00:00:00Z")
    w.change("b", "2026-03-21T00:00:00Z")
    w.event("e1", "2026-03-05T00:00:00Z", 40)
    w.event("e2", "2026-03-15T00:00:00Z", 500)
    w.event("e3", "2026-03-25T00:00:00Z", 20)  # units 41-60 of b: 10 at 2000, 10 at 100
    inv = w.close("2026-03", "2026-04-01T00:00:00Z")
    assert (cents(inv, "base"), cents(inv, "usage")) == ([1000, 2200], [40, 21])


def test_unsubscribed_from_customers_json(w):
    w.customer("n", None)
    inv = w.close("2026-03", "2026-04-01T00:00:00Z", cid="n")
    assert (inv["lines"], inv["total_cents"]) == ([], 0)


# 2. usage
def test_tier_position_carries_over_plan_change(w):
    w.change("b", "2026-03-11T00:00:00Z")
    w.event("e1", "2026-03-05T00:00:00Z", 80)
    w.event("e2", "2026-03-12T00:00:00Z", 10)
    assert cents(w.close("2026-03", "2026-04-01T00:00:00Z"), "usage") == [80, 1]


def test_events_priced_in_time_order_not_file_order(w):
    w.change("b", "2026-03-11T00:00:00Z")
    w.event("e2", "2026-03-12T00:00:00Z", 10)
    w.event("e1", "2026-03-05T00:00:00Z", 50)
    assert cents(w.close("2026-03", "2026-04-01T00:00:00Z"), "usage") == [50, 1]


def test_duplicate_event_first_row_wins(w):
    w.event("e1", "2026-03-05T00:00:00Z", 10)
    w.event("e1", "2026-03-04T00:00:00Z", 90)
    assert cents(w.close("2026-03", "2026-04-01T00:00:00Z"), "usage") == [10]


def test_duplicate_id_first_row_wins_across_periods(w):
    w.event("e1", "2026-04-05T00:00:00Z", 10, received="2026-03-20T00:00:00Z")
    w.event("e1", "2026-03-05T00:00:00Z", 10)
    assert cents(w.close("2026-03", "2026-04-01T00:00:00Z"), "usage") == []


def test_same_event_id_for_two_customers(w):
    w.customer("v", "a")
    w.event("e1", "2026-03-05T00:00:00Z", 10)
    w.event("e1", "2026-03-05T00:00:00Z", 20, cid="v")
    assert cents(w.close("2026-03", "2026-04-01T00:00:00Z", cid="v"), "usage") == [20]


def test_usage_line_that_rounds_to_zero_is_kept(w):
    w.customer("u", "micro")
    w.event("e1", "2026-03-05T00:00:00Z", 1)
    assert cents(w.close("2026-03", "2026-04-01T00:00:00Z"), "usage") == [0]


def test_usage_rounded_once_per_line(w):
    w.customer("u", "half")
    for i in range(4):
        w.event(f"e{i}", "2026-03-05T00:00:00Z", 1)
    assert cents(w.close("2026-03", "2026-04-01T00:00:00Z"), "usage") == [2]


# 3. late usage
def test_late_event_becomes_adjustment(w):
    w.event("e1", "2026-03-05T00:00:00Z", 90)
    w.close("2026-03", "2026-04-02T00:00:00Z")
    w.event("e2", "2026-03-04T00:00:00Z", 20, received="2026-04-10T00:00:00Z")  # 110 units: 100 + 5
    inv = w.close("2026-04", "2026-05-02T00:00:00Z")
    assert inv["lines"][-1] == {"kind": "adjustment", "period": "2026-03", "cents": 15}


def test_received_exactly_at_close_is_not_seen(w):
    w.event("e1", "2026-03-05T00:00:00Z", 7, received="2026-04-02T00:00:00Z")
    assert cents(w.close("2026-03", "2026-04-02T00:00:00Z"), "usage") == []


def test_adjustment_not_billed_twice(w):
    w.close("2026-03", "2026-04-02T00:00:00Z")
    w.event("e2", "2026-03-04T00:00:00Z", 20, received="2026-04-10T00:00:00Z")
    assert cents(w.close("2026-04", "2026-05-02T00:00:00Z"), "adjustment") == [20]
    assert cents(w.close("2026-05", "2026-06-02T00:00:00Z"), "adjustment") == []
    w.event("e3", "2026-03-04T00:00:00Z", 5, received="2026-06-10T00:00:00Z")
    assert cents(w.close("2026-06", "2026-07-02T00:00:00Z"), "adjustment") == [5]


def test_adjustment_comes_back_after_its_invoice_is_voided(w):
    w.close("2026-03", "2026-04-02T00:00:00Z")
    w.event("e2", "2026-03-04T00:00:00Z", 20, received="2026-04-10T00:00:00Z")
    w.close("2026-04", "2026-05-02T00:00:00Z")
    w.void("u-2026-04")
    assert cents(w.close("2026-05", "2026-06-02T00:00:00Z"), "adjustment") == [20]


def test_backdated_plan_change_gives_negative_adjustment(w):
    w.event("e1", "2026-03-20T00:00:00Z", 50)
    w.close("2026-03", "2026-04-02T00:00:00Z")
    w.change("half", "2026-03-11T00:00:00Z")
    inv = w.close("2026-04", "2026-05-02T00:00:00Z")
    assert cents(inv, "adjustment") == [-25]
    assert (inv["total_cents"], inv["credits"], inv["tax_cents"]) == (-25, [], 0)


def test_negative_subtotal_uses_no_credit_or_tax(w):
    w.customer("u", "a", tax_bp=1000)
    w.event("e1", "2026-03-20T00:00:00Z", 50)
    w.close("2026-03", "2026-04-02T00:00:00Z")
    w.change("half", "2026-03-11T00:00:00Z")
    w.grant("g", 100)
    inv = w.close("2026-04", "2026-05-02T00:00:00Z")
    assert (inv["total_cents"], inv["credits"], inv["tax_cents"]) == (-25, [], 0)


def test_old_invoice_never_adjusted(w):
    w.store.append("invoices", {"id": "u-2026-03", "customer": "u", "period": "2026-03", "lines": [{"kind": "base", "cents": 3100}], "total_cents": 3100})
    w.event("e2", "2026-03-04T00:00:00Z", 20)
    assert cents(w.close("2026-04", "2026-05-02T00:00:00Z"), "adjustment") == []


def test_later_period_never_adjusted_by_earlier_close(w):
    w.close("2026-04", "2026-05-02T00:00:00Z")
    w.event("e2", "2026-04-04T00:00:00Z", 20, received="2026-05-10T00:00:00Z")
    assert cents(w.close("2026-03", "2026-06-02T00:00:00Z"), "adjustment") == []


# 4. credits
def test_credit_order_soonest_expiry_first(w):
    w.grant("never", 5000)
    w.grant("late", 1000, expires="2027-01-01T00:00:00Z")
    w.grant("soon", 1000, expires="2026-06-01T00:00:00Z")
    inv = w.close("2026-03", "2026-04-01T00:00:00Z")
    assert inv["credits"] == [{"grant": "soon", "cents": 1000}, {"grant": "late", "cents": 1000}, {"grant": "never", "cents": 1100}]
    assert inv["total_cents"] == 0


def test_credit_ties_by_granted_at_then_id(w):
    w.grant("z", 1, granted="2026-01-01T00:00:00Z")
    w.grant("y", 1, granted="2026-01-02T00:00:00Z")
    w.grant("x", 1, granted="2026-01-02T00:00:00Z")
    assert [c["grant"] for c in w.close("2026-03", "2026-04-01T00:00:00Z")["credits"]] == ["z", "x", "y"]


def test_credit_expiry_and_grant_edges_at_close(w):
    at = "2026-04-01T00:00:00Z"
    w.grant("expired", 1, expires=at)
    w.grant("just", 1, granted=at)
    w.grant("future", 1, granted="2026-04-01T00:00:01Z")
    assert [c["grant"] for c in w.close("2026-03", at)["credits"]] == ["just"]


def test_credit_remainder_carries_and_void_gives_it_back(w):
    w.grant("g", 4000)
    assert w.close("2026-03", "2026-04-01T00:00:00Z")["credits"] == [{"grant": "g", "cents": 3100}]
    assert w.close("2026-04", "2026-05-01T00:00:00Z")["credits"] == [{"grant": "g", "cents": 900}]
    w.void("u-2026-03")
    assert w.close("2026-05", "2026-06-01T00:00:00Z")["credits"] == [{"grant": "g", "cents": 3100}]


def test_credit_of_other_customer_is_not_used(w):
    w.customer("v", "a")
    w.grant("g", 100, cid="v")
    assert w.close("2026-03", "2026-04-01T00:00:00Z")["credits"] == []


# 5. tax
def test_tax_after_credits_rounded_once(w):
    w.customer("u", "a", tax_bp=825)
    w.grant("g", 1000)
    inv = w.close("2026-03", "2026-04-01T00:00:00Z")
    assert (inv["tax_cents"], inv["total_cents"]) == (173, 2273)  # 2100 * 8.25% = 173.25


# 6. closing and voiding
def test_close_before_end_refused_and_writes_nothing(w):
    with pytest.raises(BillingError):
        w.close("2026-03", "2026-03-31T23:59:59Z")
    assert w.raw() == b""


def test_close_twice_returns_stored_invoice(w):
    w.grant("g", 5000)
    first = w.close("2026-03", "2026-04-01T00:00:00Z")
    before = w.raw()
    w.event("late", "2026-03-04T00:00:00Z", 20, received="2026-04-10T00:00:00Z")
    assert w.close("2026-03", "2026-05-01T00:00:00Z") == first
    assert w.close("2026-03", "2026-03-02T00:00:00Z") == first
    assert w.raw() == before


def test_invoice_row_keys(w):
    inv = w.close("2026-03", "2026-04-01T00:00:00Z")
    assert set(inv) == {"id", "customer", "period", "closed_at", "lines", "credits", "tax_cents", "total_cents"}
    assert clock.parse(inv["closed_at"]) == datetime(2026, 4, 1, tzinfo=timezone.utc)


def test_reclose_ids_and_find_voided(w):
    w.close("2026-03", "2026-04-01T00:00:00Z")
    row = w.void("u-2026-03", "2026-04-02T00:00:00Z")
    assert row == {"void": "u-2026-03", "at": "2026-04-02T00:00:00Z"}
    assert w.close("2026-03", "2026-04-03T00:00:00Z")["id"] == "u-2026-03-r2"
    w.void("u-2026-03-r2")
    assert w.close("2026-03", "2026-04-04T00:00:00Z")["id"] == "u-2026-03-r3"
    assert find_invoice(w.store, "u-2026-03")["id"] == "u-2026-03"
    assert find_invoice(w.store, "nope") is None


def test_void_unknown_or_twice_refused(w):
    w.close("2026-03", "2026-04-01T00:00:00Z")
    with pytest.raises(BillingError):
        w.void("nope")
    w.void("u-2026-03")
    before = w.raw()
    with pytest.raises(BillingError):
        w.void("u-2026-03")
    assert w.raw() == before


def test_void_refused_while_adjusted_elsewhere(w):
    w.close("2026-03", "2026-04-02T00:00:00Z")
    w.event("e2", "2026-03-04T00:00:00Z", 20, received="2026-04-10T00:00:00Z")
    w.close("2026-04", "2026-05-02T00:00:00Z")
    with pytest.raises(BillingError, match="u-2026-04"):
        w.void("u-2026-03")
    w.void("u-2026-04")
    w.void("u-2026-03")


def test_other_customers_adjustment_does_not_block_void(w):
    w.customer("v", "a")
    w.close("2026-03", "2026-04-02T00:00:00Z")
    w.close("2026-03", "2026-04-02T00:00:00Z", cid="v")
    w.event("e2", "2026-03-04T00:00:00Z", 20, received="2026-04-10T00:00:00Z", cid="v")
    w.close("2026-04", "2026-05-02T00:00:00Z", cid="v")
    assert w.void("u-2026-03")["void"] == "u-2026-03"


def test_old_invoice_can_be_voided_and_reclosed(w):
    w.store.append("invoices", {"id": "u-2026-03", "customer": "u", "period": "2026-03", "lines": [{"kind": "base", "cents": 1}], "total_cents": 1})
    assert w.close("2026-03", "2026-04-02T00:00:00Z")["total_cents"] == 1
    w.void("u-2026-03")
    assert w.close("2026-03", "2026-04-02T00:00:00Z")["id"] == "u-2026-03-r2"


# 7. export and CLI
def test_export_columns_and_rows(w):
    w.customer("u", "a", tax_bp=1000)
    w.store.append("invoices", {"id": "u-2026-02", "customer": "u", "period": "2026-02", "lines": [{"kind": "base", "cents": 9}], "total_cents": 9})
    w.grant("g", 100)
    w.close("2026-03", "2026-04-02T00:00:00Z")
    w.event("e2", "2026-03-04T00:00:00Z", 20, received="2026-04-10T00:00:00Z")
    w.close("2026-04", "2026-05-02T00:00:00Z")
    w.close("2026-05", "2026-06-02T00:00:00Z")
    w.void("u-2026-05")
    assert export_csv(w.store).splitlines() == [
        "invoice,customer,period,base_cents,usage_cents,total_cents,adjustment_cents,credit_cents,tax_cents",
        "u-2026-02,u,2026-02,9,0,9,0,0,0",
        "u-2026-03,u,2026-03,3100,0,3300,0,100,300",
        "u-2026-04,u,2026-04,3100,0,3432,20,0,312",
    ]


def test_cli_void(w, capsys):
    w.close("2026-03", "2026-04-01T00:00:00Z")
    args = [str(w.root), "void", "u-2026-03", "--at", "2026-04-02T00:00:00Z"]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out) == {"void": "u-2026-03", "at": "2026-04-02T00:00:00Z"}
    assert main(args) == 1
    assert capsys.readouterr().err.startswith("error: ")
