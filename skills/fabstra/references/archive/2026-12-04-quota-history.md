# quota.md history (moved 2026-12-04, word for word)

Nothing here is a rule; the live text is ../quota.md.

## Why Sol and Astra hold the critic seats

Each model sits where it leads: Fable in the planner seat; GPT-6.2 Sol in the
critic and executor seats by default, and GPT-6.2 Astra on the hard-reasoning
rows and as Sol's backup (JC 2026-11-18; OpenAI: "Use GPT-6.2 Astra for the
most demanding tasks or GPT-6.2 Sol for complex work at lower cost."). The
older evidence for a GPT critic seat is bench/results/results.csv (GPT-6 era).

$CODEX_PRO_LOGIN (Pro) also has separate
GPT-5.3-Codex-Spark windows that only `spark` draws on (verified 2026-09-06:
Astra native on Pro spawned `spark` and the child rollout ran on
`gpt-5.3-codex-spark`).

## The fast pin

- **Standing fast window (reviews, always on - JC 2026-11-01), on since 2026-09-28, no end date - JC 2026-10-03:
  stays on until JC says stop (opened by JC 2026-09-28 to spend weekly
  quota before the reset).** The native homes hold `service_tier = "fast"`
  for the whole window (decision 3, JC 2026-12-03: tier settings unchanged):
  no `fast` word needed, and runs do not end with `codex-fast off`.

  **Reviews fast (JC, 2026-11-01, "always"):** the design review and
  Reviewer A/B run read-only on this path (transport.md "Standing fast
  window: reviews"). JC accepted the 2.5x drain on the Pro login that caused
  the 2026-10-17 retirement. Lane B's Astra build runs on a native home too
  (lane-b.md), so the window speeds it. The scheduled task
  `CodexFastOff-2026-10-04` is disabled (2026-10-03); turning the window off

- **Fast pin - "sol fast", "astra fast", `/fabstra ... fast`.** The word `fast` in the
  invocation or brief turns on Codex Fast mode (`service_tier = "fast"`)
  for this run's launches on the `.codex-pro` home (the Pro login; JC's
  standing choice since 2026-09-14, after the Business seat ran out of
  credits): `codex-fast on` before the first launch,
  `codex-fast off` after the run's last native job ends (fix rounds
  included), `fast` written beside the effort in RUN.md and in the usage-log
  notes. Bare targets `.codex-pro` by default; pass `biz` to `codex-fast`
  only when JC asks for the Business seat by name. The launch then carries
  the `CODEX_HOME="${CODEX_PRO_HOME:-$HOME/.codex-pro}" CODEX_DIRECT=1` prefix (or uses
  the `codex-pro` shim) - the config switch alone does nothing on another
  home. Fast is a service tier, not an effort: the Codex
  catalogue advertises the fast tier for both `gpt-6.2-sol` and
  `gpt-6.2-astra` (2026-11-18; speed-up not yet measured), and both native homes
  passed the 6.2 re-probe on 2026-11-22 (a rejected launch still hops by the
  hop rules, transport.md, Model pins). Earlier
  measurements: Astra streamed about 2x faster, `gpt-6.1-sol` about 2x (advertised and verified 2026-10-13; it ran at standard speed before), GPT-6 Sol / Terra / Luna 1.5x, every request on that
  login's pool costs 2.5x, and children the parent spawns inherit it (`spark`
  has no fast tier and stays standard, and is Pro-home only - a fast run
  on `.codex-pro` can use `spark` directly). It reaches only a
  native home - verified 2026-09-06 on Pro and 2026-09-10 on `.codex-biz`
  (`x-codex-routing-hint: model=gpt-6-astra;tier=priority` on the websocket
  handshake): the paid 8319 API seat ignores it, and the report names the
  home each review ran on. A `-c service_tier=fast`
  flag on the command line is not enough (verified 2026-09-10: the turn
  showed `service_tier: None` and no handshake hint); the config switch is
  the only door. Without the word, standard tier; a slow run is never a
  reason to turn it on yourself. The fast pin and the Pro-home surfaces
  (surfaces.md) are the two reasons to pin the Codex parent (Sol, or Astra on
  an Astra row) to `.codex-pro`; otherwise the picker chooses the home.

## Failure signatures

A `result` that reads
"stream disconnected before completion", or a Codex stream stuck on
"Reconnecting n/5" until its phase fails (seen 2026-12-03 on `.codex-biz`,
1 h 53 min, login alive), is an upstream stream drop, not quota: check the
home's usage endpoint first (`allowed: true`, `limit_reached: false` = not
quota; the endpoint is never evidence that a 6.2 id is available), then
relaunch the same spec once on the alternate home with `--fresh`
(transport.md, "Reviewer A on the alternate home (fallback)").

Lane W stays retired (2026-09-27); `scripts/lanew_log.py` stays live as the usage logger that `geminipro.py` and `astrapro.py` import, and lane-w.md is a historical page in the shared fabstra clone only. The non-gating Pro consult seat (pro-consult.md) exists since 2026-10-17; it never replaces a gate or review seat.

## Old patterns

- Pre-2026-12-03: every ChatGPT login in the CLIProxyAPI router (8317) was a pool of its own, rotated under `proxy-pin both`; builds rotated on the router from 2026-11-22; quota and 502 diagnoses read the router's error texts. Retired for FabStra seats JC 2026-12-03; full text in `quota.md` under `.fabstra/backup-2026-12-03-nocliproxy/`.
