from . import clock
from .money import round_div
from .pricing import price_units


def close_period(store, customer_id, period, closed_at):
    """Bill one customer for one period, store the invoice and return it."""
    customer = store.customer(customer_id)
    plan = store.plan(customer["plan"])
    start, end = clock.period_bounds(period, customer["tz"])

    lines = [{"kind": "base", "cents": plan["base_cents"]}]
    used = millicents = 0
    for event in store.rows("events"):
        if event["customer"] == customer_id and start <= clock.parse(event["ts"]) < end:
            millicents += price_units(plan["tiers"], used, event["qty"])
            used += event["qty"]
    if used:
        lines.append({"kind": "usage", "cents": round_div(millicents, 1000)})

    invoice = {
        "id": f"{customer_id}-{period}",
        "customer": customer_id,
        "period": period,
        "lines": lines,
        "total_cents": sum(line["cents"] for line in lines),
    }
    store.append("invoices", invoice)
    return invoice


def find_invoice(store, invoice_id):
    for row in store.rows("invoices"):
        if row["id"] == invoice_id:
            return row
    return None
