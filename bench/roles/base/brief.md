# Feature: plan changes, late usage, credits, tax and voids

Today `close_period` bills one fixed plan. We need the rules below. Keep the public
names and signatures that exist (`close_period(store, customer_id, period, closed_at)`,
`find_invoice(store, invoice_id)`, `export_csv(store)`, `cli.main(argv)`, everything in
`Store`), because other teams' scripts import them. Add `void_invoice(store, invoice_id, at)`
to `billing/invoice.py`. `closed_at` and `at` are aware datetimes. Standard library only.

## 1. Plan changes and proration

- New file `plan_changes.jsonl`: `{"customer", "plan", "effective_at"}`. `plan` may be `null`,
  which means not subscribed. The plan in force at an instant is the change with the latest
  `effective_at` at or before it; for equal `effective_at` the later row in the file wins.
  Before a customer's first change, the `plan` in `customers.json` is in force.
- Split the period into segments with one plan each. A change to the plan already in force is
  not a new segment.
- Each segment pays its share of its plan's base fee by elapsed real time over the elapsed real
  time of the whole period. Round cumulatively: a segment's base cents are the rounded running
  total up to and including it, minus the rounded running total before it. So splitting a
  period between two plans with the same fee always adds up to exactly that fee.
- Base line: `{"kind": "base", "plan", "from", "to", "cents"}`, `from`/`to` being the segment's
  bounds as stored instants. Unsubscribed segments get no line.

## 2. Usage

- Events are priced in order of `ts`, then `id`, each on the plan in force at its `ts`.
- The tier position carries on across plan changes inside a period: 80 units on plan A, then
  the next unit on plan B is unit 81 of plan B's tiers. It starts at zero each period.
- Usage while unsubscribed is free and does not move the tier position.
- One line per segment that has priced events: `{"kind": "usage", "plan", "from", "to", "cents"}`,
  rounded once per line, also when it comes to 0 cents.
- The same event `id` sent twice for one customer counts once: the first row in the file wins,
  even if the rows differ. Two customers may use the same id for different events.

## 3. Late usage

- Events may carry `received_at`; when it is missing the event was received at its `ts`.
  A close only sees events received strictly before its `closed_at`.
- When closing a period, look at every earlier period of that customer that has an active
  (not voided) invoice. Work out that period's usage again with what is known now (the usage
  lines it would have) and compare it with what has been billed for it so far: the
  usage lines of its own invoice plus any adjustment lines for it on other active invoices. If
  there is a difference, add one line `{"kind": "adjustment", "period", "cents"}`. It can be
  negative, for example after a back-dated plan change. Base fees are never adjusted.
- Invoices written before this feature are final: never adjust them. New invoices store
  `closed_at`, old ones do not have it.
- Line order on an invoice: base lines in time order, usage lines in time order, adjustments in
  period order.

## 4. Credits

- New file `grants.jsonl`: `{"id", "customer", "cents", "granted_at", "expires_at"}`;
  `expires_at` may be `null` (never expires).
- A grant is usable at a close when `granted_at <= closed_at` and it has not expired
  (`expires_at > closed_at`). Use the grant that expires soonest first, never-expiring
  ones last; ties by `granted_at`, then `id`.
- Credits reduce the subtotal (the sum of all lines) to zero at most. Store what was used as
  `"credits": [{"grant", "cents"}]`, in the order used, positive amounts only. What an active
  invoice used is gone; what a voided invoice used is available again.

## 5. Tax and total

- `customers.json` may have `tax_bp` (basis points, 1000 = 10%); missing means 0.
- Tax is on the subtotal after credits, rounded once. `total_cents` = subtotal - credits + tax.
- If the subtotal is zero or negative, use no credits and charge no tax; the total is the
  subtotal.

## 6. Closing and voiding

- A new invoice row has `id, customer, period, closed_at, lines, credits, tax_cents,
  total_cents`.
- Closing before the period has ended (`closed_at` before its end) is a `BillingError`.
- Closing a period that already has an active invoice returns that stored invoice and writes
  nothing, whatever `closed_at` is.
- `void_invoice` appends `{"void": <invoice id>, "at"}` to `invoices.jsonl` and returns that
  row. An unknown or already voided invoice is a `BillingError`. So is voiding an invoice while
  another active invoice carries an adjustment for its period; the message names that other
  invoice. Old invoices can be voided too.
- A period closed again after a void gets the id `<customer>-<period>-r2`, then `-r3`, and so on.
- `find_invoice` still finds voided invoices.

## 7. Export and CLI

- `export_csv` leaves out voided invoices and adds the columns `adjustment_cents`,
  `credit_cents` (positive) and `tax_cents`. Old invoices export 0 in them.
- `python -m billing.cli <dir> void <invoice> --at <instant>` prints the void row as JSON.

Done means `python -m pytest -q` passes, the new behaviour has tests, and every rule above
holds together with `docs/CONVENTIONS.md`. Do not edit the existing tests.
