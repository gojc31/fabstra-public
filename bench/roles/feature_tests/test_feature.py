import json

import pytest

from billing import clock
from billing.invoice import close_period, void_invoice
from billing.store import Store

PLANS = {"basic": {"base_cents": 3000, "tiers": [{"up_to": None, "unit_millicents": 1000}]},
         "pro": {"base_cents": 6000, "tiers": [{"up_to": None, "unit_millicents": 500}]}}


@pytest.fixture
def store(tmp_path):
    (tmp_path / "customers.json").write_text(json.dumps({"acme": {"tz": "UTC", "plan": "basic", "tax_bp": 1000}}))
    (tmp_path / "plans.json").write_text(json.dumps(PLANS))
    return Store(tmp_path)


def test_plan_change_splits_the_month(store):
    store.append("plan_changes", {"customer": "acme", "plan": "pro", "effective_at": "2026-04-16T00:00:00Z"})
    inv = close_period(store, "acme", "2026-04", clock.parse("2026-05-01T00:00:00Z"))
    assert [line["cents"] for line in inv["lines"]] == [1500, 3000]
    assert inv["tax_cents"] == 450


def test_late_usage_is_adjusted_next_month(store):
    close_period(store, "acme", "2026-04", clock.parse("2026-05-01T00:00:00Z"))
    store.append("events", {"id": "e", "customer": "acme", "ts": "2026-04-03T00:00:00Z", "qty": 7, "received_at": "2026-05-09T00:00:00Z"})
    inv = close_period(store, "acme", "2026-05", clock.parse("2026-06-01T00:00:00Z"))
    assert inv["lines"][-1] == {"kind": "adjustment", "period": "2026-04", "cents": 7}


def test_void_then_close_again(store):
    close_period(store, "acme", "2026-04", clock.parse("2026-05-01T00:00:00Z"))
    void_invoice(store, "acme-2026-04", clock.parse("2026-05-02T00:00:00Z"))
    assert close_period(store, "acme", "2026-04", clock.parse("2026-05-03T00:00:00Z"))["total_cents"] == 3300
