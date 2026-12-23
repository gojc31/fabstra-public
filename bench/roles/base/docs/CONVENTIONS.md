# Conventions

- Money is `int` cents. Unit prices are `int` millicents (1 cent = 1000 millicents). No floats anywhere in money code.
- Rounding to cents is half away from zero, always through `money.round_div`.
- Instants are stored as ISO-8601 UTC strings ending in `Z` and handled as aware UTC datetimes (`clock.parse` / `clock.fmt`).
- A billing period is a calendar month in the CUSTOMER's timezone, written `YYYY-MM`, half-open: start included, end excluded.
- `*.jsonl` files are append-only. Never rewrite or delete a row. State such as "is this voided" or "how much of this is left" is derived by reading rows, not stored in a second place.
- A crash can leave a torn last line without a newline. `Store.rows` skips it and `Store.append` starts a fresh line after it. Go through those two methods.
- Rows written by old versions stay on disk for ever. Readers must cope with fields that are missing.
- Anything the caller did wrong raises `BillingError`. The CLI turns that into `error: <message>` on stderr and exit code 1.
- `export.py` feeds the finance team's import macro, which reads columns by position.
