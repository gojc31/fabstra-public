# FabStra quota, failure signatures, and the fast pin

Contents: Why Sol and Astra hold the critic seats; The fast pin; Astra blocked, how to read it

Reached from: fabstra SKILL.md - on any 429/400/502/stream error, and before honouring a "fast" word

Related:
> The launch commands these errors come out of are in transport.md.
> The rest of the effort rubric the fast pin belongs to is in phases.md.
> the Codex transport -> transport.md
## Why Sol and Astra hold the critic seats

Each model sits where it leads: Fable in the planner seat; GPT-6.2 Sol in the
critic and executor seats by default, and GPT-6.2 Astra on the hard-reasoning
rows and as Sol's backup (JC 2026-11-18; OpenAI: "Use GPT-6.2 Astra for the
most demanding tasks or GPT-6.2 Sol for complex work at lower cost."). The
older evidence for a GPT critic seat is bench/results/results.csv (GPT-6 era).

**Sol and Astra quota: every ChatGPT login in the proxy is a separate pool.** All
logins in `~/.cli-proxy-api/codex-*.json` serve `gpt-6-astra` and
`gpt-6.1-sol`; 8317 serves `gpt-6.2-sol` and `gpt-6.2-astra` since 2026-11-18,
but not every login is proven for 6.2 (the native `.codex-biz` login rejected
6.2 on 2026-11-18; a rejection follows "Astra blocked, how to read it"); meters are per seat, not per workspace, and the same email in
two workspaces is two pools. Never quote a percentage from memory: run
`bcost` (windows per login) or `verify-codex-logins` (pool + disabled flags)
at the start of a run. Business seats have a 5-hour and a 7-day window,
premium and Pro seats one 7-day window; the proxy cools a 429'd login down
and rotates on. $CODEX_PRO_LOGIN (Pro) also has separate GPT-5.3-Codex-Spark
windows that only `spark` draws on (verified 2026-09-06: Astra native on Pro
spawned `spark` and the child rollout ran on `gpt-5.3-codex-spark`). With
`proxy-pin both` (standing) every login rotates; `proxy-pin team` disables
only the Pro file. "Out of credits" is not a 429: a seat that runs dry keeps
being round-robined until the credit check disables it. The proxy
remembers a credential's last error per model, so a login that once answered
"not supported" for a model is not retried until the proxy restarts. Never
edit a `~/.cli-proxy-api/*.json` file in place to nudge it - a failed
rewrite can leave it empty; restart the proxy instead. Spend Astra on the Astra rows - an architecture or data-model decision, a plan whose check you cannot state, "break it", a re-review after a Sol miss on a P1 - and let Sol hold every other gate, parent and review seat (the xhigh six at xhigh) and Terra/Luna do the routed typing.

## The fast pin (last bullet of the effort rubric)

- **Standing fast window (reviews, always on - JC 2026-11-01; builds rotate on the router since 2026-11-22), on since 2026-09-28, no end date - JC 2026-10-03:
  stays on until JC says stop (opened by JC 2026-09-28 to spend weekly
  quota before the reset).** `.codex-pro` (the Pro login) and
  `.codex-biz` ($CODEX_BIZ_LOGIN) both hold `service_tier = "fast"` for
  the whole window: no `fast` word needed, and runs do not end with
  `codex-fast off`. **Builds rotate (JC 2026-11-22):** Codex-side builds, Codex-column fixes
  and their write probes (`--write`) launch on the router - prefix line
  `unset CODEX_HOME CODEX_DIRECT`, no picker, standard tier - so the proxy
  spreads them over every ChatGPT login (`proxy-pin both`) instead of
  draining gojc31 Pro; log `router (builds rotate)`. **Business fast pin
  (JC 2026-11-25; OpenAI gives ChatGPT Business fast mode at no extra charge
  through 2026-12-31):** while `~/.codex-fast-pin` is live (its `until=` line,
  2026-12-30; it lapses by itself), a `--write` launch first runs
  `H=$(codex-fast-home build) || H=`: a non-empty `H` is a pinned Business
  home (round-robin over the pin's `homes=` line: `.codex-biz`, `.codex-dave`, `.codex-softwave` as of 2026-11-25), so the build runs native and fast on it (hop rule 7:
  write probe on that home first); an empty `H` (no pin, or every pinned home
  skipped) is the router launch above. `build` never returns `.codex-pro`.
  Reviews also take the pinned homes first and fall back to `.codex-pro` only
  when every pinned home is skipped. Log `fast (Business pin, <home>)`. A
  usage limit on a pinned home: skip it until its reset day
  (`echo "biz <YYYY-MM-DD>" >> ~/.codex-fast-skip`; a dated line lapses after
  that PHT day) and tell JC once, because the seat may hold a banked reset
  only JC uses. Read-only
  Codex-transport launches (the Codex review fallback) go native on the home the
  picker prints: `H=$(codex-fast-home) || H=`,
  then `CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" task ...` only when `H` is
  non-empty (an empty `H` first runs `unset CODEX_HOME CODEX_DIRECT`, so an
  inherited native selection cannot survive; `~/bin/codex-fast-home` prints the
  home: while the Business pin is live, the pinned homes first, round-robin among
  them, then `.codex-pro` only when every pinned home is skipped; with no live pin,
  round-robin over `.codex-pro` / `.codex-biz`; `codex-fast-home peek` shows the
  next one without advancing). A usage-limit error on one home -> append it to
  the skip file with its reset date, `echo "pro <reset YYYY-MM-DD>" >> ~/.codex-fast-skip`
  (`<home> <reset YYYY-MM-DD>`, one home per line; the picker skips the home
  through that PHT day and takes it back the day after; a bare name is never
  written, because the picker would skip it until someone removes the line),
  and relaunch. When every home is skipped the picker prints "codex-fast-home:
  all fast homes skipped (<list>) - use the router launch (quota.md)" to
  stderr and exits 3, so `H` is empty: run the router launch with no prefix
  (standard tier, rotating the other logins) for builds, or the proxy
  `claude -p` command for reviews, and log it. Log `fast
  (standing window, <home>)` beside the effort in RUN.md. **Reviews fast again (JC, 2026-11-01, "always"):**
  the design review and Reviewer A/B run read-only on this fast path
  (transport.md "Standing fast window: reviews"), not on the proxy
  `claude -p` commands, which stay the fallback when every home is skipped
  or the Codex CLI fails. JC accepted the 2.5x drain on the Pro login that
  caused the 2026-10-17 retirement. Lane B
  stays on `claude -p`. The scheduled task
  `CodexFastOff-2026-10-04` is disabled (2026-10-03); turning the window off
  is a manual `codex-fast off pro` + `off biz` when JC says so - then this
  bullet is void: run `codex-fast status pro` / `status biz`, turn off
  anything still on, `rm -f ~/.codex-fast-rr ~/.codex-fast-skip`, and fall
  back to the rules below.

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
  the `codex-pro` shim) - the config switch alone does nothing if the job
  runs through the router. Fast is a service tier, not an effort: the Codex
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
  handshake): the `claude -p` transport and anything through the proxy
  ignore it - Lane B always; the design review and Reviewer A/B only when
  they fall back to the proxy command (every fast home skipped, or the Codex
  CLI failing) - and the report names the transport each review ran on. A `-c service_tier=fast`
  flag on the command line is not enough (verified 2026-09-10: the turn
  showed `service_tier: None` and no handshake hint); the config switch is
  the only door. Without the word, standard tier; a slow run is never a
  reason to turn it on yourself. The fast pin and the Pro-home surfaces
  (surfaces.md) are the two reasons to launch the Codex parent (Sol, or Astra
  on an Astra row) on a native home; otherwise it rotates over every login in
  the proxy.

## Astra blocked, how to read it (Phase 3)

**Astra blocked, how to read it:** this reads the same for Sol and Astra,
each with its own id. Quota errors are 429 "All credentials
for model gpt-6.2-sol are cooling down" (or `gpt-6.2-astra`; every login spent or cooling) or
"usage_limit_reached" from the proxy, or 503 "auth_unavailable: no auth available (providers=codex ...)" (every login refused - seen 2026-11-17 with an upstream 402 deactivated_workspace; on a 6.2 id it may be a remembered per-login model rejection rather than spent quota, so the paid API seat also needs the usage-endpoint check - transport.md, "API seat (OpenAI credits)"), or a Codex job that fails within
seconds with the same text. A 400 "not supported when using Codex with a
ChatGPT account", or any other model-rejected / unsupported-model error on a
6.2 id, means that login or home has lost or not yet gained the model; it is
not quota, and the launch hops by the hop rules (transport.md,
"Model pins (GPT-6.2)"); a surface job stays on the Pro home (surfaces.md,
"Codex surface rules (Pro home)"). A 502 from the
proxy on a model id is usually a proxy binary that predates the model -
check `cli-proxy-api.exe --version` (7.3.12 is the verified version for
`gpt-6-astra` and `gpt-6-luna`; 7.2.157 lacked Sol and Luna; 8317 served
`gpt-6.2-sol` and `gpt-6.2-astra` on 2026-11-18)
before concluding that; a current proxy can also
relay an upstream 502, which a retry a minute later tells apart. `gpt-6.1-sol` verified served 2026-09-30 (proxy 7.3.12; native Codex needs CLI 0.159.2+). A `result`
that reads "API Error: stream error: stream disconnected before completion"
after a few turns is an upstream stream drop, not quota (seen 2026-09-05 at
turn 9 of an Astra review with the account at 7% used): check the usage
endpoint first (`allowed: true`, `limit_reached: false` = not quota), then
relaunch the same spec once (`--fresh` on the Codex transport - it is a
Codex-companion flag only; a proxy `claude -p` relaunch or hop is simply a new
invocation). Both models' quota errors cover every login; a cooling model
hops by the hop rules (transport.md, Model pins), then the "Reviewer
fallback" table.

Lane W stays retired (2026-09-27); `scripts/lanew_log.py` stays live as the usage logger that `geminipro.py` and `astrapro.py` import, and lane-w.md is a historical page in the shared fabstra clone only. The non-gating Pro consult seat (pro-consult.md) exists since 2026-10-17; it never replaces a gate or review seat.
Codex-only breakages: "Codex CLI is not installed" means the PATH shims are
missing; an auth error on the router path is the proxy key or a proxy
credential (`MODEL_ROUTER_KEY` vs config.yaml, then `expired`/`disabled` in
the `~/.cli-proxy-api/codex-*.json` files) before it is `codex login`, which
only matters for `CODEX_DIRECT=1`; a job whose pid
is dead while its record still says running is most often a mid-turn
message that killed a foreground launch - read the job log's last lines
first (a crash or timeout looks different), then relaunch it through the
background call. These are diagnoses to check, not verdicts. Always say
which reviewer and transport ran and why. What replaces a blocked or
cooling seat is the table in transport.md, "Reviewer fallback".

Your own pass over the build is never the only review; never silently skip
review. Effort comes from the effort rubric; never drop below its floor to
save time.

