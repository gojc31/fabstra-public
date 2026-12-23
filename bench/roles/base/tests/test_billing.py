import json

import pytest

from billing import clock
from billing.cli import main
from billing.errors import BillingError
from billing.export import export_csv
from billing.invoice import close_period, find_invoice
from billing.money import round_div
from billing.store import Store

PLANS = {"basic": {"base_cents": 1000, "tiers": [{"up_to": 100, "unit_millicents": 500}, {"up_to": None, "unit_millicents": 250}]}}


@pytest.fixture
def store(tmp_path):
    (tmp_path / "customers.json").write_text(json.dumps({"acme": {"tz": "Australia/Sydney", "plan": "basic"}}))
    (tmp_path / "plans.json").write_text(json.dumps(PLANS))
    return Store(tmp_path)


def test_round_half_away_from_zero():
    assert [round_div(n, 1000) for n in (1500, 2500, -1500, 1499)] == [2, 3, -2, 1]


def test_close_base_and_usage(store):
    store.append("events", {"id": "e1", "customer": "acme", "ts": "2026-03-10T00:00:00Z", "qty": 150})
    inv = close_period(store, "acme", "2026-03", clock.parse("2026-04-02T00:00:00Z"))
    assert inv["id"] == "acme-2026-03"
    assert inv["total_cents"] == 1000 + 63
    assert find_invoice(store, "acme-2026-03") == inv


def test_period_is_local_month(store):
    store.append("events", {"id": "e1", "customer": "acme", "ts": "2026-02-28T13:30:00Z", "qty": 10})
    inv = close_period(store, "acme", "2026-03", clock.parse("2026-04-02T00:00:00Z"))
    assert inv["total_cents"] == 1005


def test_export_first_six_columns(store):
    close_period(store, "acme", "2026-03", clock.parse("2026-04-02T00:00:00Z"))
    rows = [line.split(",")[:6] for line in export_csv(store).splitlines()]
    assert rows == [["invoice", "customer", "period", "base_cents", "usage_cents", "total_cents"],
                    ["acme-2026-03", "acme", "2026-03", "1000", "0", "1000"]]


def test_torn_line_is_skipped_and_not_glued(store):
    (store.root / "events.jsonl").write_text('{"id": "e1", "cus')
    store.append("events", {"id": "e2", "customer": "acme", "ts": "2026-03-10T00:00:00Z", "qty": 1})
    assert [e["id"] for e in store.rows("events")] == ["e2"]


def test_cli_unknown_customer(store, capsys):
    assert main([str(store.root), "close", "nobody", "2026-03", "--at", "2026-04-02T00:00:00Z"]) == 1
    assert capsys.readouterr().err == "error: unknown customer: nobody\n"


def test_unknown_plan_is_a_billing_error(store):
    with pytest.raises(BillingError):
        store.plan("gold")
