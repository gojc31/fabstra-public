# pro-consult.md history

Moved word for word out of pro-consult.md on 2026-12-04. Nothing here changes what a run does.

## Why Neon is the default Gemini model

Why Neon (JC chose it 2026-11-19): two blind rounds found no
detectable quality difference, Neon at medium answered in 62 s against
Carbon's 90 s, and it costs about 28% less per call from 2026-12-01
(`.fabstra/REPORT-neon-bakeoff.md`).

## Carbon against Astra Pro

Measured 2026-11-13 on three past consult briefs: Astra Pro named the decisive
point in 3 of 3 and Carbon in 0 of 3 (1 of 3 with a tuned brief); every Carbon
answer carried a wrong or mislabelled mechanism claim; Carbon gave the more
buildable detail and answered in 20-32 s.

## Hydrogen probe

faster and lighter than Carbon (verified live 2026-11-15: `geminipro
--status` lists gemini-flash-lite, gemini-4-hydrogen, gemini-pro,
gemini-carbon).

## Reviewer G's record

Its record, so leads weigh it: 2026-11-17 hit rate review 3 of 10, plan 13 of 63 (`scripts/gemini-hitrate.py`); 2026-11-13 every test answer carried a wrong mechanism claim; Google's Neon card (2026-11-18) claims a security lead (CWE-Bench v2, SEC-bench Pro, vendor numbers) and warns of hallucinations.

## App meter

one short Neon app answer used about 5% of the app's 5-hour meter (2026-12-01; Carbon under 1%).

## Pro consult timing

A job takes 2-4 minutes (measured 2026-10-17: 2m21s, 3m55s); a cold launcher
  start adds about 2 more (it hash-checks its 6,032 runtime files first).

## Google AI Pro

- The Gemini seats need an active Google AI Pro plan. A lapse or a removed
  app model makes the app fallback fail (the API path does not depend on
  it); it is skipped the same way.

## Gemini API prices as read in 2026-11

Gemini API (geminipro's primary route, 2026-11-18): the `gemini-api` CLI with
the paid key on a billed project (Tier 1 prepay, verified 2026-11-18). Prices
per 1M tokens, input / output (output includes thinking tokens): Neon
(`gemini-4-neon`, the default model) $3 / $15 flat, no free tier (read
2026-11-19 on aistudio.google.com/docs/pricing); Carbon (`gemini-4-carbon`,
the spare) $2 / $10 through
2026-11-30 and $4 / $20 from 2026-12-01 (verified 2026-11-18 on
ai.google.dev/gemini-api/docs/pricing, re-read 2026-11-19 on
aistudio.google.com/docs/pricing); Hydrogen (`gemini-4-hydrogen`)
$1.50 / $7.50 (UNVERIFIED).
