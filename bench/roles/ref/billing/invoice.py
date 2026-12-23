from datetime import timedelta

from . import clock
from .errors import BillingError
from .money import round_div
from .plans import segments
from .pricing import price_units

TICK = timedelta(microseconds=1)


def invoice_rows(store):
    return [row for row in store.rows("invoices") if "void" not in row]


def active_invoices(store, customer_id=None):
    voided = {row["void"] for row in store.rows("invoices") if "void" in row}
    return [
        row for row in invoice_rows(store)
        if row["id"] not in voided and customer_id in (None, row["customer"])
    ]


def find_invoice(store, invoice_id):
    for row in invoice_rows(store):
        if row["id"] == invoice_id:
            return row
    return None


def base_lines(store, parts):
    whole = (parts[-1][1] - parts[0][0]) // TICK
    lines = []
    running = billed = 0
    for since, until, plan_id in parts:
        if plan_id is None:
            continue
        running += store.plan(plan_id)["base_cents"] * ((until - since) // TICK)
        cents = round_div(running, whole) - billed
        billed += cents
        lines.append({"kind": "base", "plan": plan_id, "from": clock.fmt(since), "to": clock.fmt(until), "cents": cents})
    return lines


def usage_lines(store, customer_id, parts, closed_at):
    seen = set()
    events = []
    for row in store.rows("events"):
        if row["customer"] != customer_id or row["id"] in seen:
            continue
        seen.add(row["id"])
        at = clock.parse(row["ts"])
        if clock.parse(row.get("received_at") or row["ts"]) < closed_at:
            events.append((at, row["id"], row["qty"]))
    events.sort()
    lines = []
    used = 0
    for since, until, plan_id in parts:
        inside = [qty for at, _, qty in events if since <= at < until]
        if plan_id is None or not inside:
            continue
        tiers = store.plan(plan_id)["tiers"]
        millicents = 0
        for qty in inside:
            millicents += price_units(tiers, used, qty)
            used += qty
        lines.append({"kind": "usage", "plan": plan_id, "from": clock.fmt(since), "to": clock.fmt(until), "cents": round_div(millicents, 1000)})
    return lines


def adjustment_lines(store, customer_id, tz, period, closed_at):
    active = active_invoices(store, customer_id)
    lines = []
    for invoice in sorted(active, key=lambda row: row["period"]):
        if invoice["period"] >= period or "closed_at" not in invoice:
            continue
        parts = segments(store, customer_id, *clock.period_bounds(invoice["period"], tz))
        due = sum(line["cents"] for line in usage_lines(store, customer_id, parts, closed_at))
        billed = sum(line["cents"] for line in invoice["lines"] if line["kind"] == "usage")
        billed += sum(
            line["cents"] for other in active for line in other["lines"]
            if line["kind"] == "adjustment" and line["period"] == invoice["period"]
        )
        if due != billed:
            lines.append({"kind": "adjustment", "period": invoice["period"], "cents": due - billed})
    return lines


def use_credits(store, customer_id, amount, closed_at):
    spent = {}
    for invoice in active_invoices(store, customer_id):
        for credit in invoice.get("credits", []):
            spent[credit["grant"]] = spent.get(credit["grant"], 0) + credit["cents"]
    usable = []
    for grant in store.rows("grants"):
        expires = clock.parse(grant["expires_at"]) if grant.get("expires_at") else None
        granted = clock.parse(grant["granted_at"])
        if grant["customer"] == customer_id and granted <= closed_at and (expires is None or expires > closed_at):
            usable.append(((expires is None, expires or granted, granted, grant["id"]), grant))
    credits = []
    for _, grant in sorted(usable, key=lambda item: item[0]):
        cents = min(amount, grant["cents"] - spent.get(grant["id"], 0))
        if cents > 0:
            credits.append({"grant": grant["id"], "cents": cents})
            amount -= cents
    return credits


def close_period(store, customer_id, period, closed_at):
    """Bill one customer for one period, store the invoice and return it.

    Closing a period that already has an active invoice returns that invoice.
    """
    customer = store.customer(customer_id)
    start, end = clock.period_bounds(period, customer["tz"])
    for invoice in active_invoices(store, customer_id):
        if invoice["period"] == period:
            return invoice
    if closed_at < end:
        raise BillingError(f"period {period} has not ended")

    parts = segments(store, customer_id, start, end)
    lines = base_lines(store, parts)
    lines += usage_lines(store, customer_id, parts, closed_at)
    lines += adjustment_lines(store, customer_id, customer["tz"], period, closed_at)
    subtotal = sum(line["cents"] for line in lines)
    credits, tax = [], 0
    if subtotal > 0:
        credits = use_credits(store, customer_id, subtotal, closed_at)
        subtotal -= sum(credit["cents"] for credit in credits)
        tax = round_div(subtotal * customer.get("tax_bp", 0), 10000)

    earlier = sum(1 for row in invoice_rows(store) if row["customer"] == customer_id and row["period"] == period)
    invoice = {
        "id": f"{customer_id}-{period}" + (f"-r{earlier + 1}" if earlier else ""),
        "customer": customer_id,
        "period": period,
        "closed_at": clock.fmt(closed_at),
        "lines": lines,
        "credits": credits,
        "tax_cents": tax,
        "total_cents": subtotal + tax,
    }
    store.append("invoices", invoice)
    return invoice


def void_invoice(store, invoice_id, at):
    """Cancel an active invoice and return the stored void row."""
    active = active_invoices(store)
    invoice = next((row for row in active if row["id"] == invoice_id), None)
    if invoice is None:
        raise BillingError(f"no active invoice: {invoice_id}")
    for other in active:
        if other["customer"] == invoice["customer"] and other["id"] != invoice_id and any(
            line["kind"] == "adjustment" and line["period"] == invoice["period"] for line in other["lines"]
        ):
            raise BillingError(f"{invoice_id} is adjusted by {other['id']}; void that first")
    row = {"void": invoice_id, "at": clock.fmt(at)}
    store.append("invoices", row)
    return row
