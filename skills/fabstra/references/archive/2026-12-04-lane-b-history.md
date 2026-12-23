# lane-b.md history

Moved word for word out of lane-b.md on 2026-12-04. Nothing here changes what a run does.

## Fan-out budget

Budget: a solo xhigh Astra slice ran 2-3M input tokens on 2026-09-05, so
three slices cost about one `max` run with children.

## Effort

Effort: xhigh for builds; `max` only for a final
review - on 2026-09-05 a max-effort Astra build spent its first ten minutes
reading every test file.

## Old patterns

- Pre-2026-12-03: Lane B ran only on the proxy router (a proxy `claude -p` Astra build with context pins, `proxy-pin status`, and a proxy review command for Reviewer S). Retired JC 2026-12-03; full text in `lane-b.md` under `.fabstra/backup-2026-12-03-nocliproxy/`.
