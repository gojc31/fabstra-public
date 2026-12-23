# FabStra quota, failure signatures, and the fast pin

Contents: Codex homes and their quota; The fast pin; Astra blocked, how to read it

Related: launch commands, hop rules and "Reviewer fallback" -> transport.md; the rest of the effort rubric -> phases.md; past measurements and retired routes -> archive/2026-12-04-quota-history.md.

## Codex homes and their quota

- **Every native Codex home is its own pool**, except `~/.codex` and
  `.codex-pro`, which share one (both primary Pro). Both models share one window
  per home. The homes and their owners: transport.md, "Routing policy".
- Meters are per seat, not per workspace, and the same email in two workspaces
  is two pools. Business seats have a 5-hour and a 7-day window, premium and
  Pro seats one 7-day window. primary Pro also has separate
  GPT-5.3-Codex-Spark windows that only `spark` draws on.
- Never quote a percentage from memory: run `bcost` (windows per home) at the
  start of a run.
- "Out of credits" is not a 429: a home that runs dry answers with its own
  error.
- `~/bin/codex-home-alive` marks a revoked home, so the picker skips it. JC
  signs it in again with `codex login` under that `CODEX_HOME`. Never edit a
  home's `auth.json` by hand.
- **GPT-6.3 Astra (`gpt-6.3-astra`) is the sole Codex gate, parent,
  and review seat** on Pro and Business homes (JC 2026-12-12: 3× quota, 25% faster;
  `gpt-6.2-sol` and `gpt-6.2-astra` retired on Codex — `pro-review` web bridge is
  the only place `gpt-6.2-sol` stays), and Terra/Luna/Spark do cheap Codex sub-typing.

## The fast pin (last bullet of the effort rubric)

**The standing fast window is open until JC says stop (JC 2026-10-03).** The
native homes hold `service_tier = "fast"` for the whole window, so no `fast`
word is needed and no run ends with `codex-fast off`.

- **The picker**, `~/bin/codex-fast-home` (`peek` shows the next home without
  advancing), skips a revoked home and a home in the skip file. Exit 3, with
  nothing on stdout: no home left.
- **Business fast pin** (JC 2026-11-25; OpenAI gives ChatGPT Business fast mode
  at no extra charge through 2026-12-31): `~/.codex-fast-pin` is live until its
  `until=` date, 2026-12-31, and lapses by itself. Its `homes=` line lists the configured
  pinned home slugs (for example `biz ...`).
- **A gate or review** runs `codex-fast-home`: the pinned homes first,
  round-robin, then `.codex-pro` (the Pro anchor); with no live pin,
  round-robin over `.codex-pro` / `.codex-biz`. Exit 3 -> the alternate home,
  then hop rule 1's last step (transport.md, Model pins).
- **A build** (`--write`: Codex-side builds, Codex-column fixes and their write
  probes) takes its home from one `codex-fast-home build` per run, which
  also moves the round-robin on for the next run: a pinned home, or the Pro anchor
  `.codex-pro` when no pinned home qualifies, never an unpinned Business home
  (JC 2026-12-03, "Pro anchor only"). Exit 3: the Pro anchor is skipped or dead
  too -> straight to the other model's row, then the Claude builders
  (transport.md, Codex transport), with no retry without `build`. The build
  launches on the home its write probe checked, never with an empty `H`, and
  never on a home without a write verdict (hop rule 7; the probe itself is the
  one job that runs without one).
- **Log**, beside the effort in RUN.md: `fast (Business pin, <home>)` when the
  pin is live and the home is in its `homes=` line; on any other home a review
  logs `fast (standing window, <home>)`, a build `fast (Pro anchor, <home>)`.
- **A usage limit on one home** (also "Your workspace is out of credits" from a
  T3 child) -> append it to the skip file with its reset
  date, `echo "pro <reset YYYY-MM-DD>" >> ~/.codex-fast-skip` (one `<home>
  <reset YYYY-MM-DD>` per line; the picker skips the home through that PHT day
  and takes it back the day after). Never write a bare name: the picker would
  skip that home until someone removes the line. Tell JC once for a Business
  home (the seat may hold a banked reset only JC uses), then relaunch on the
  home the picker prints next.
- **Closing the window**, only when JC says so: `codex-fast off pro` and
  `codex-fast off biz`, check with `codex-fast status pro` / `codex-fast status
  biz`, turn off anything still on, then `rm -f ~/.codex-fast-rr
  ~/.codex-fast-skip`. The same native routes then run at standard tier.

**The word `fast` while the window is closed** ("sol fast", "astra fast",
`/fabstra ... fast`) turns Codex Fast mode on for this run's launches on
`.codex-pro`, JC's standing choice: `codex-fast on` before the first launch,
`codex-fast off` after the run's last native job ends (fix rounds included),
`fast` beside the effort in RUN.md and in the usage-log notes. Every launch
then carries `CODEX_HOME="${CODEX_PRO_HOME:-$HOME/.codex-pro}" CODEX_DIRECT=1`: the
switch does nothing on another home, and a `-c service_tier=fast` flag does not
work. Pass `biz` to `codex-fast` only when JC asks for the Business seat by
name. Without the word, standard tier; a slow run is never a reason to turn
fast on yourself.

**What fast is:** a service tier (`priority`/`fast`), not an effort, for `gpt-6.3-astra`
(note: `gpt-6.3-astra` does not support `ultrafast` or `pro` mode; both Pro and Business homes serve `gpt-6.3-astra` on Fast tier). Every request costs that login's pool 2.5x (Business logins: standard rate through 2026-12-31, https://developers.openai.com/codex/pricing), and the children
the parent spawns inherit it (`spark` has no fast tier). It reaches only a
native home: the paid 8319 API seat ignores it. The report names the home each
review ran on.

Only a closed-window `fast` run and the Pro-home surfaces (surfaces.md) pin the
Codex parent to `.codex-pro`; otherwise the picker chooses the home.

## Astra blocked, how to read it (Phase 3)

This reads the same for Sol and Astra, each with its own id. These are
diagnoses to check, not verdicts.

| What you see | What it is | What to do (transport.md) |
|---|---|---|
| The job fails within seconds with "You've hit your usage limit", `usage_limit_reached`, a 429 with "usage limit" or "rate limit" quota wording, or a 402 `deactivated_workspace` | quota on that home | it retires only that home for the call: hop rule 1 |
| A 400 "not supported when using Codex with a ChatGPT account", or any other model-rejected / unsupported-model error on a 6.3/6.2 id | that home has not yet gained the model (e.g. Business home before 6.3 rollout) or CLI is below `0.177.1`; not quota | hop rules 2 and 3; a surface job stays on the Pro home (surfaces.md, "Codex surface rules (Pro home)") |
| A `result` that reads "stream disconnected before completion", or a stream stuck on "Reconnecting n/5" until its phase fails | an upstream stream drop, not quota: check the home's usage endpoint first (`allowed: true`, `limit_reached: false` = not quota; the endpoint is never evidence that a 6.2 id is available) | relaunch the same spec once on the alternate home with `--fresh` ("Reviewer A on the alternate home (fallback)") |
| Both models out on every home | confirm it: `python "$MODEL_ROUTER_HOME/scripts/fabstra-review-round.py" quota` (exit 0 confirmed out, 1 a route answered, 2 unknown) | the "Reviewer fallback" rows that need it |
| "Codex CLI is not installed" | the PATH shims are missing: `~/bin/codex` (bash) and `codex.cmd` beside it (cmd, PowerShell) | - |
| An auth error on a native home (401, "sign in again") | a revoked login: `codex-home-alive` marks it and the picker skips it | JC signs it in again (`codex login` under that `CODEX_HOME`) |
| A job whose pid is dead while its record still says running | most often a mid-turn message that killed a foreground launch; read the job log's last lines first (a crash or timeout looks different) | relaunch it through the background call |

Always say which reviewer and home ran and why. What replaces a blocked or
cooling seat is the table in transport.md, "Reviewer fallback". Your own pass
over the build is never the only review; never silently skip review. Effort
comes from the effort rubric; never drop below its floor to save time.
