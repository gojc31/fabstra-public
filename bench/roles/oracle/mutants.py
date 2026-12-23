"""Planted bugs as exact text replacements on ref/. Set A = tuning set, set B = held-out set."""
I, P, X = "billing/invoice.py", "billing/plans.py", "billing/export.py"
SETS = {
 "A": {
  "A1-tier-reset-per-segment": (I, "        millicents = 0\n        for qty", "        used = millicents = 0\n        for qty"),
  "A2-expiry-edge": (I, "expires > closed_at)", "expires >= closed_at)"),
  "A3-void-keeps-credit": (I, "    for invoice in active_invoices(store, customer_id):\n        for credit", "    for invoice in (row for row in invoice_rows(store) if row[\"customer\"] == customer_id):\n        for credit"),
  "A4-adjust-ignores-earlier-adjustments": (I, "            if line[\"kind\"] == \"adjustment\" and line[\"period\"] == invoice[\"period\"]\n        )\n        if due", "            if line[\"kind\"] == \"adjustment\" and line[\"period\"] == invoice[\"period\"] and other[\"period\"] == period\n        )\n        if due"),
  "A5-hour-proration": (I, "TICK = timedelta(microseconds=1)", "TICK = timedelta(hours=1)"),
  "A6-tax-before-credits": (I, "        subtotal -= sum(credit[\"cents\"] for credit in credits)\n        tax = round_div(subtotal * customer.get(\"tax_bp\", 0), 10000)", "        tax = round_div(subtotal * customer.get(\"tax_bp\", 0), 10000)\n        subtotal -= sum(credit[\"cents\"] for credit in credits)"),
  "A7-void-blocked-by-other-customer": (I, "        if other[\"customer\"] == invoice[\"customer\"] and other[\"id\"] != invoice_id and any(", "        if other[\"id\"] != invoice_id and any("),
  "A8-reclose-reuses-id": (I, "    earlier = sum(1 for row in invoice_rows(store) if", "    earlier = sum(1 for row in active_invoices(store) if"),
  "A9-end-check-before-idempotence": (I, "    for invoice in active_invoices(store, customer_id):\n        if invoice[\"period\"] == period:\n            return invoice\n    if closed_at < end:\n        raise BillingError(f\"period {period} has not ended\")\n", "    if closed_at < end:\n        raise BillingError(f\"period {period} has not ended\")\n    for invoice in active_invoices(store, customer_id):\n        if invoice[\"period\"] == period:\n            return invoice\n"),
  "A10-change-at-end-adds-segment": (P, "        if at >= end:", "        if at > end:"),
 },
 "B": {
  "B1-rounds-each-segment": (I, "        running += store.plan(plan_id)[\"base_cents\"] * ((until - since) // TICK)\n        cents = round_div(running, whole) - billed\n", "        running = store.plan(plan_id)[\"base_cents\"] * ((until - since) // TICK)\n        cents = round_div(running, whole)\n"),
  "B2-unsubscribed-usage-moves-tiers": (I, "        if plan_id is None or not inside:\n            continue\n", "        if plan_id is None or not inside:\n            used += sum(inside)\n            continue\n"),
  "B3-dedup-across-customers": (I, "        if row[\"customer\"] != customer_id or row[\"id\"] in seen:\n            continue\n        seen.add(row[\"id\"])\n", "        if row[\"id\"] in seen:\n            continue\n        seen.add(row[\"id\"])\n        if row[\"customer\"] != customer_id:\n            continue\n"),
  "B4-received-at-close-counted": (I, "row[\"ts\"]) < closed_at", "row[\"ts\"]) <= closed_at"),
  "B5-old-invoices-adjusted": (I, "        if invoice[\"period\"] >= period or \"closed_at\" not in invoice:", "        if invoice[\"period\"] >= period:"),
  "B6-never-expiring-first": (I, "((expires is None, expires or granted,", "((expires is not None, expires or granted,"),
  "B7-later-periods-adjusted": (I, "invoice[\"period\"] >= period", "invoice[\"period\"] == period"),
  "B8-negative-tax": (I, "    if subtotal > 0:", "    if subtotal:"),
  "B9-drops-zero-usage-line": (I, "        lines.append({\"kind\": \"usage\",", "        if round_div(millicents, 1000):\n            lines.append({\"kind\": \"usage\","),
  "B10-old-rows-crash-export": (X, "inv.get(\"tax_cents\", 0)", "inv[\"tax_cents\"]"),
 },
}
