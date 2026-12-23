# phases.md history

Moved word for word out of phases.md on 2026-12-04. Nothing here changes what a run does.

## Model ids

`gpt-6.2-sol` and `gpt-6.2-astra` are the primary ids since
2026-11-18, `gpt-6.1-sol` and `gpt-6-astra` the fallback pins; native Codex
needs CLI 0.159.2+.

## Effort rubric

On Sol each step up roughly doubled wall time (xhigh reviews 4-6 min
on 2026-09-04).

## Claude seat efforts

| Tier | Seat | Effort | Why this level |
|---|---|---|---|
| mechanical | `model-router:builder` | low | the spec is exact text or a known pattern and names the check that proves it |
| contract | `model-router:builder` | medium | Opus 5.5's own default; a written contract leaves little to discover |
| hard | `model-router:builder` | high | verification and edge cases decide the result |
| hard in the xhigh six (SKILL.md); any task after its second miss at high | `model-router:builder` | xhigh | there a missed edge case costs more than the tokens |
| Reviewer C | `scripts/fable-review.py` (Fable 5.2, fresh context, plan credits); fallback `model-router:reviewer` (Opus 5.5) | high | the starting level for Fable 5.2 and the review floor |
| Reviewer C, on a build in the xhigh six | `scripts/fable-review.py` (Fable 5.2, fresh context, plan credits); fallback `model-router:reviewer` (Opus 5.5) | xhigh | JC's decision, 2026-11-10: there a missed defect costs more than the tokens |
| Design block | `model-router:designer` | high | JC's decision, 2026-11-27: high is the design point (effort-trial.md) |

- **The lead's own effort** is the session setting, which JC owns. The design point is `high` on Fable 5.2 and on Opus 5.5: on Fable 5.2 most of the gain is in by `high`, and `xhigh` or `max` add tokens and self-review subagents with no gain measured on this flow.

- **Retired seat names (historical - never call)**, for reading old logbooks: `builder-low` = `model-router:builder` at low; `builder-medium` = builder at medium; `builder-high` = builder at high; the old `builder` with no effort = builder at xhigh; `reviewer-xhigh` = `model-router:reviewer` at xhigh; the old `reviewer` with no effort = reviewer at high.

## Fix threshold

On 2026-11-23 the
  logbooks showed 94% of findings accepted with a repro and 93% without one.

## Review cap

Late-round audit
  2026-11-23 (blind, 29 sampled round-4+ items): round 4 held 3 P1 / 10 P2 /
  6 P3, round 5 1 P1 / 1 P2 / 2 P3, rounds 6, 7 and 9 no P1 (2 P2 / 3 P3);
  the 7 real-harm items were all on excluded client builds (money,
  customer-facing, client-data or PII), none on internal tooling.

On
  2026-11-23, 73 of 254 logged builds had gone to round 4 or later.

## Moved from phases.md (2026-12-10 prompt audit, M6)

- Growth stop (JC 2026-12-05) measurement: Sol review rounds grew Neon builds' production code 87-188% past feature-complete (x.com/leodev 2026-12-04).
- Hydrogen fix check turned off by default and made opt-in ("hydrogen fix") by the 2026-12-09 unhobble: 0 real of 4 leads across 1,004 logbooks.
- Plan-source contract check (JC 2026-12-02): source is fofr's GEMINI.md rule 5.

## Old patterns

- Pre-2026-12-03 (JC 2026-12-03): Sol and Astra also rode every ChatGPT login in the CLIProxyAPI router on 127.0.0.1:8317 (the `codex` shims added `-c model_provider=router`; builds rotated there), and Lane D let a proxy GPT model lead the run (references/archive/2026-12-03-lane-d.md). Full text: `.fabstra/backup-2026-12-03-nocliproxy/`.
- Proxy: 7.2.157 did not know GPT-6 Sol/Luna; 7.3.12 (verified 2026-09-23) serves `gpt-6-astra`, `gpt-6-sol`, `gpt-6-luna`; `gpt-6.1-sol` verified served 2026-09-30.
- 2026-11-18: GPT-6.2 Sol became the default gate seat and Codex parent; GPT-6.2 Astra the hard-reasoning seat and Sol's backup (run gpt62-sol-main; plugin version set at release).
- Routing: the per-prompt Jev tag line and the batched tagging call were retired 2026-09-28; the lead tags every task from the routing rubric.
- Seats: through 1.10.50 (2026-11-10) Fable 5.1 orchestrated. Opus-tier builder: `model-router:builder` (xhigh), logged `arm=builder eligible=post-trial`; Sonnet- and Haiku-tier tasks built on `general-purpose` with `model: "sonnet"` / `"haiku"`; Reviewer C was a fresh Fable 5.1.
