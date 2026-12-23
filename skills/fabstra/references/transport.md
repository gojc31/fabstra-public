# FabStra transport - the crew, the routing policy, and every launch command

Contents: The crew in full; Model pins (GPT-6.3 Astra); Standing fast window: reviews; Codex transport; Codex write probe; Reviewer fallback; API seat (OpenAI credits); Claude on credits seat (pool); Reviewer C on credits (fable-review.py); Phase 1b launch - DESIGN REVIEW; Phase 3 launch - ADVERSARIAL REVIEW

Related: Codex errors/quota/fast pin -> `quota.md`; specs -> `specs.md`; phases/pairing -> `phases.md`; history -> `archive/2026-12-04-transport-history.md`.

## The crew in full

| Role | Model and effort | How it runs |
|---|---|---|
| GATE SEAT (Phase 1b) & REVIEWER A (Phase 3 Claude/Gemini work) | **GPT-6.3 Astra (`gpt-6.3-astra`)** (sole Codex gate/review seat since 2026-12-12; `gpt-6.2-sol`/`gpt-6.2-astra` retired on Codex); effort per rubric (`phases.md`) | read-only Codex transport on `codex-fast-home` ("Standing fast window: reviews"); launch/stream failure -> 1 relaunch on alternate home -> "Reviewer fallback" |
| REVIEWER B | retired (2026-12-12; when Astra cools on every home, fall straight to Reviewer G stand-in or fresh Opus 5.6) | - |
| REVIEWER C (Codex-built work; xhigh parallel second reviewer; fresh-Claude fallback rows) | fresh **Opus 5.6** `high` (`xhigh` on xhigh-six; optional `--model claude-fable-5-2` pin) | "Reviewer C on credits (`fable-review.py`)": script on plan credits (Opus 5.6 default) -> credits pool -> T3 Max rotation -> `model-router:reviewer` (Opus 5.6) |
| CLAUDE BUILDERS (every tier, default for all builds & UI) | Claude Opus 5.6: mechanical `low`, contract `medium`, hard `high`, hard in xhigh-six or 2nd miss at high `xhigh` (`phases.md`) | credits first from plain terminal/scheduled task ("Claude on credits seat (pool)"), else Agent `model-router:builder` with `effort` passed and no `model` (log `seat=model-router:builder effort=<effort>`). `"sonnet max"` pin -> `model-router:sonnet-max` (Sonnet 5.6) for contract tier. All Claude + ChatGPT pools spent -> wait for quota, logged in RUN.md |
| CODEX-SIDE BUILDER (overflow / explicit Astra ask only) | `gpt-6.3-astra` parent at rubric effort; children from launch home's `agents/`: `sol` (Astra `high`, hard), `terra` (GPT-6.1 Terra `high`, contract), `luna` (GPT-6 Luna `medium`, mechanical), `spark` (GPT-5.3-Codex-Spark `medium`, mechanical; `~/.codex-pro/agents` only, separate quota pool) | "Codex transport" with `--write` + Astra-parent clause (`specs.md`). Respect xhigh-six |
| SOLO BUILDER (Lane B) | GPT-6.3 Astra `xhigh` (Claude builders when Astra spent on all homes) | `lane-b.md` |
| PRO CONSULT (advisory) | GPT-6 Astra Pro (`chatgpt-web/gpt-6-pro`) on ChatGPT Pro allowance | `astrapro`, background Bash (`pro-consult.md`) |
| GEMINI CONSULT & REVIEWER G (advisory; G round-1 real build; stand-in only on non-excluded Claude work) | Gemini 4 Neon (`gemini-neon` = `gemini-4-neon`, thinking `medium`, `high` on xhigh rows), spare Carbon (`gemini-carbon`); excluded builds: Neon paid API only, redacted, no spare | `geminipro`, background Bash, paid API first (`pro-consult.md`) |
| HELIUM (supersedes Hydrogen; quick & fix checks; advisory) | `gemini-helium` (fallback `gemini-4-hydrogen`) | `geminipro <run-slug> <name> --model gemini-helium ...`, background Bash (T3: Ultra `gemini-helium` or `opencode` `google-ai-plan/gemini-4-hydrogen`; `pro-consult.md`) |
| ANTIGRAVITY (Reviewer AG, builder; advisory) | `t3-code.md`, "Antigravity in T3" | T3 `delegate_task` (`t3-code.md`). `agyseat` CLI parked (`archive/agyseat-cli.md`) |

**Routing policy.** Astra runs ONLY on native Codex homes (JC 2026-12-03): companion with `CODEX_HOME=<home> CODEX_DIRECT=1`, or in T3 `delegate_task` on `codex-fast-home build`'s instance for builds only (`t3-code.md`). Reviews ALWAYS stay on read-only companion (T3 child is not read-only). Never `claude -p` on subscription Astra (paid 8319 API seat is the sole `claude -p` GPT route). `codex:rescue` and `/codex:adversarial-review` are not FabStra transports.

Homes: `.codex-biz` (T3 `codex-business`, $CODEX_BIZ_LOGIN Business); `~/.codex` (T3 `codex`, primary Pro); `.codex-pro` (primary Pro, shared pool with `~/.codex`, Pro anchor + `spark` + Browser/Computer Use/image_gen); optional extra fast-pin homes (e.g. `.codex-team`, `.codex-extra`) configured via `codex-fast-home`.

`codex-fast-home` picks review/gate home; `codex-fast-home build` picks `--write` home (probe + build share it). Every companion call sets non-empty `CODEX_HOME`. **Alternate home:** `"${CODEX_HOME:-$HOME/.codex}"` if call ran on `.codex-biz`/Business home, else `"${CODEX_BIZ_HOME:-$HOME/.codex-biz}"` (used for launch/stream relaunch and hop walks).

## Model pins (GPT-6.3 Astra)

**GPT-6.3 Astra (`gpt-6.3-astra`)** is the sole Codex subscription gate/build/review model (JC 2026-12-12: 3× quota, 25% faster, native audio/video, 272k standard / 872k max context). `gpt-6.2-sol` and `gpt-6.2-astra` are retired on Codex (`pro-review` web bridge is the only place `gpt-6.2-sol` stays).

| Seat | Model id | Fallback when cooling/rejected across all homes |
|---|---|---|
| Astra (sole Codex gate/build/review seat) | `gpt-6.3-astra` | Cross-family fallback: Reviewer G stand-in / fresh Opus 5.6 (builds -> Claude builders) |

- **Windows & CLI floor:** Native Codex reads context from its catalogue (pass no context env var). Requires **Codex CLI `0.177.1+`** (older returns `not supported`).
- **Always pass effort:** Default is `medium`; `none` is rejected. Always pass `--effort` (T3: `reasoningEffort`); companion stops at `xhigh` (`persistent` is opt-in only via T3 child or `CODEX_ALLOW_MAX=1`).
- **Hop rules (single source of truth).** Bounded by **tried `(home, model id)` pairs** per seat call (never relaunch a tried pair; T3 child counts as its home). Keep `gpt-6.3-astra` on every eligible home (home-bound tasks stay on that home; others walk picker homes -> authorized alternate home once -> Reviewer fallback / Claude builders):
  1. **Cooling** (quota error per `quota.md`): retire that pair, append skip-file line, relaunch on next picker home (`--write` follows rule 7) until picker exits 3 -> alternate home -> Reviewer fallback (never self-review).
  2. **Model-rejected** (unsupported model, no quota error): retry `gpt-6.3-astra` on next permitted untried home; log rejection without marking quota spent.
  3. **Rejected on all eligible homes:** Reviewer fallback (builds -> Claude builders). Never swap to Sol or older Astra.
  4. **Effort:** Carry effective effort after excluded-category floor (`xhigh` on xhigh-six overrides lower pins; write probe stays `low`).
  5. **Fresh launch:** Always `--fresh` on companion / new T3 child on build. Never mutate a running model or revisit a spent home.
  6. **Parent clause:** Keep Astra-parent clause + Xhigh-six line across homes (`specs.md`; single-thread task may omit delegation).
  7. **Write builds hop only to probed homes:** Any home change on `--write` build/fix requires `codex-write=ok` for this folder; unprobed home runs "Codex write probe" first with its own `CODEX_HOME` prefix (not `peek`), `blocked` -> Claude builders. A probe hopping by rules 1-3 records its verdict for the home it ran on (or adopts an existing verdict if it lands on a probed home); the build launches on that same home.
  8. **Capacity** ("at capacity" / overloaded / 503 with no quota text; NOT a skip-file quota error): try alternate home (rule 7 if `--write`); if already on alternate or home-bound, ONE retry of the same pair after 60 s (sole exception to tried-pairs bound); capacity again -> Reviewer fallback / Claude builders. Log `capacity <id> on <home>`.
- Legacy `/fabsol` runs keep `.fabsol/RUN.md`; new runs write `.fabstra/RUN.md`.

## Standing fast window: reviews (always on - JC 2026-11-01; quota.md)

Gates (Phase 1b) and Reviewer A (Phase 3) run read-only (no `--write`) on `codex-fast-home` (2.5x Pro drain accepted 2026-11-01). One background Bash call (`timeout: 3400000`, cwd = project dir, `$C` below):
```bash
H=$(codex-fast-home) || { echo "codex-fast-home: no native home - Reviewer fallback (transport.md)"; exit 3; }; echo "home=$H"   # alternate-home relaunch: H='<alternate home>'
O=$(CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" task --background --fresh --model gpt-6.3-astra --effort <effort> --prompt-file <spec>); L=$?; printf '%s\n' "$O"
J=$(printf '%s\n' "$O" | grep -oE "task-[a-z0-9]+-[a-z0-9]+" | head -1)
[ "$L" = 0 ] && [ -n "$J" ] || { echo "launch failed - alternate-home row"; exit 4; }; echo "job=$J"
S=$(CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" status "$J" --wait --timeout-ms 3300000 --poll-interval-ms 30000 --json); printf '%s\n' "$S"
printf '%s' "$S" | J="$J" python -c 'import json,os,sys; j=json.load(sys.stdin).get("job") or {}; sys.exit(0 if j.get("id") == os.environ["J"] and j.get("status") == "completed" else 1)' 2>/dev/null || { echo "job $J not completed - no findings saved"; exit 5; }
CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" result "$J" > <scratch>/fabstra-review-<name>-findings.md
```
(Design gate saves `fabstra-design-<name>-findings.md`.) Log fast tag (`quota.md`) in RUN.md. On non-completion:
- Usage limit -> `echo "<home> <reset YYYY-MM-DD>" >> ~/.codex-fast-skip` (`quota.md`) -> next picker home.
- Exit 3 (picker dry) -> alternate home if untried -> "Reviewer fallback".
- Model rejection / capacity -> hop rules 2, 3, 8.
- Exit 4, launch/stream failure, or hang past wait -> 1 relaunch on alternate home -> "Transport failure" row ("Reviewer A on the alternate home").
- Exit 5 (not `completed`): if still running, re-run ONLY `S=` + check + `result` on `$J` (never relaunch); if `failed`/`cancelled`, handle per error (`quota.md`).
- When fast window is closed, reviews keep this route at standard tier.

## Codex transport (Codex-side builds & fixes; `$C` definition)

`$C` = `$(ls -d ~/.claude/plugins/cache/openai-codex/codex/*/scripts/codex-companion.mjs | sort -V | tail -1)` (`ls` parent dir if version updates).

1. **Launch + wait** — background Bash (`run_in_background: true`, `timeout: 3400000`, cwd = project dir) on the probed home `codex-fast-home build` printed (never foreground):
   ```bash
   H='<home>'; echo "home=$H"   # the probed home, never a second pick
   O=$(CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" task --background --fresh --write --model gpt-6.3-astra --effort <effort> --prompt-file <scratch>/fabstra-<name>.md); L=$?; printf '%s\n' "$O" | tee <scratch>/codex-job-<name>.txt
   J=$(printf '%s\n' "$O" | grep -oE "task-[a-z0-9]+-[a-z0-9]+" | head -1)
   [ "$L" = 0 ] && [ -n "$J" ] || { echo "launch failed - alternate-home row"; exit 4; }; echo "job=$J"
   CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" status "$J" --wait --timeout-ms 3300000 --poll-interval-ms 30000 --json
   ```
   Always `--model gpt-6.3-astra`, `--effort <rubric>` (max `xhigh`), absolute `--prompt-file`, `--fresh` (never `--resume`/`--resume-last`). Log `home=<home>` + fast tag.
   - `codex-fast-home build` exit 3 -> Claude builders (never retry without `build`).
   - Exit 4 / stream failure -> alternate home (probed first per hop rule 7). Quota / rejection / capacity -> hop rules 1, 2, 3, 7, 8.
   - Still running at wait end -> re-run `status` line only on `$J` (background).
   - `--write` ONLY for builds, fixes, write probe, concept renders. Surface jobs use `surfaces.md`. `fast` while window closed -> `codex-fast on/off` (`quota.md`).
2. **Fetch:** `node "$C" result <job-id>` from same cwd.

## Codex write probe (once per folder + home, before first `--write`)

Run from project folder in background Bash on target build home (`codex-fast-home build`; exit 3 -> Claude builders; hop home uses explicit `CODEX_HOME`, never `peek`):

```bash
H='<build home or hop home>'   # if none picked yet: H=$(codex-fast-home build) || { echo "codex-fast-home: no native home - use the Claude builders"; exit 3; }
echo "home=$H"
P=$(basename "$(printf %s "$H" | tr '\134' /)"); M=".fabstra/codex-write-probe-<slug>-$P.txt"
rm -f "$M"
printf 'Probe task. Create the file %s containing the current UTC date, the word ok and the text %s, then report DONE with the file path. Do nothing else.\n' "$M" "<slug> $P" > <scratch>/fabstra-probe-<name>.md
O=$(CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" task --background --fresh --write --model gpt-6.3-astra --effort low --prompt-file <scratch>/fabstra-probe-<name>.md); L=$?; printf '%s\n' "$O"
J=$(printf '%s\n' "$O" | grep -oE "task-[a-z0-9]+-[a-z0-9]+" | head -1)
[ "$L" = 0 ] && [ -n "$J" ] || { echo "probe launch failed - no verdict"; exit 4; }; echo "job=$J"
CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" status "$J" --wait --timeout-ms 600000 --poll-interval-ms 15000 --json
```

Always `low` effort regardless of build effort/floor.
- **Pass:** `$M` exists with today's UTC date + `ok` + `<slug> <home>` (lead reads it). Delete `$M` (`rm -f "$M"`), log `codex-write=ok <date> home=<home>` in RUN.md (carry forward).
- **Blocked:** missing or EPERM/BLOCKED -> log `codex-write=blocked <date> home=<home>` -> BUILDER takes all tasks for that home.
- **No verdict:** quota/model-rejected hops per rules 1-3 & 7; verdict binds final home and build follows it.
- Verdict is per folder + home; re-probe if Codex CLI, companion, or sandbox config changes. Never assume.

## Reviewer fallback

One table for Phase 1b gate and Phase 3 Reviewers A/C (log every row + reason in RUN.md). **Fresh Opus 5.6** = new `claude-opus-5-6` review via "Reviewer C on credits (`fable-review.py`)" attempt order; record the actual model. `claude-fable-5-2` runs only on an explicit pin.

| Situation | Design gate | Reviewer A (Phase 3) |
|---|---|---|
| Gemini-built scope, Astra unavailable on all permitted homes | gate rows below | fresh Opus 5.6 (never G/AG; reuse the xhigh Reviewer C if present) |
| Astra cooling on every native home, confirmed quota (`codex-fast-home` exit 3, then `python "$MODEL_ROUTER_HOME/scripts/fabstra-review-round.py" quota` from project dir exits 0; exit 1 = route answered, relaunch there; exit 2 = unknown -> blocks paid seat & stand-in, use "Transport failure" row) | API seat on OpenAI credits ONLY on JC's go naming it in this run (else next row): `gpt-6.3-astra` at subscription effort; log `"API seat, OpenAI credits"` | Reviewer G stands in (`pro-consult.md`; never on excluded work; log `"Reviewer G stood in"`). No qualifying answer OR contained change -> API seat on same JC go (`"API seat, OpenAI credits"`) |
| Astra cooling on all eligible homes + API seat unavailable/failed (Phase 3: and no qualifying G answer) | fresh Opus 5.6 `high` (`xhigh` on xhigh-six); log `"same-family review, GPT seats cooling"` (+ `", excluded work"` on excluded) | same fresh Opus 5.6 + log line (on excluded work nothing sensitive leaves Claude login) |
| Model rejected on all eligible homes (hop rule 3) | fresh Opus 5.6 at effective effort >= `high` (`xhigh` on xhigh-six); log `"model rejected on every route"` | same fresh Opus 5.6 + log line (Codex builds/fixes/probes -> Claude builders; never authorizes API seat) |
| Transport failure: failed to START on both native homes (picker + alternate; launch/stream/hang, not quota or model rejection) | fresh Opus 5.6 at effective effort >= `high` (`xhigh` on xhigh-six); log `"transport failure on <home> and <home>, fresh Opus 5.6 (same-family review)"` | same fresh Opus 5.6 + log line (Lane B reuses existing Reviewer C once) |

Excluded work: Reviewer G never counts (excluded outcome applies regardless). Never skip design gate on a real build or run it twice with identical spec. Build with no reviewer waits. Codex-built always goes to Reviewer C. `--bare` children skip `~/.claude` hooks (excluded check runs on parent launch; auth-JSON guard doesn't enter child).

## API seat (OpenAI credits)

Paid on port 8319: last resort for Astra gate/review (never builds), ONLY on JC's explicit go naming it in this run + `fabstra-review-round.py quota` exit 0. JC's OpenAI API keys are paused since 2026-11-20: unless JC named this seat in the brief, treat as unavailable without asking and take next row. With his go, read `api-seat.md` first.

## Claude on credits seat (pool)

Headless `claude -p` through credits-only pool proxy on `127.0.0.1:8318` (no purchased credits, auto-reload off, no invoicing; excluded work allowed with no marker).
- **When first (JC 2026-11-21):** plain terminal or scheduled task with usable pool -> every Claude build runs here before Agent seat. From T3 Code, VS Code, or desktop app, credits refuse child -> counts as dry (never strip/fake entrypoint).
- **Pool selection:** no `--client` for own/cross-client work; `--client <slug>` for that client only (dry client pool falls back to JC's `pool`, never another client's). Non-script `--bare` build launches carry `--append-system-prompt-file "$MODEL_ROUTER_HOME/skills/fabstra/references/verify-rule.md"`.
- **Command** (background Bash, `timeout: 3700000`):
```bash
python "$MODEL_ROUTER_HOME/scripts/credits-run.py (maintainer's machine only - not shipped)" --tier <tier> --spec <scratch>/fabstra-build-<name>.md --out <scratch>/fabstra-build-<name>.json --cwd <project>   # client: --client <slug>
```
  `--tier` (all Opus 5.6): `opus-low` (mechanical), `opus-medium` (contract), `opus-high` (hard), `opus` (xhigh). Report: `<scratch>/fabstra-build-<name>.report.md`. Exits: `3` not plain/no pool (nothing ran); `4` refused/failed/timeout 3600s (check `.stderr.txt` + disk edits); `2` bad arg (fix & retry).
- **Fallback:** exit 3, refusal, MCP/plugin-skill need, or spec with advisor tool block (`advisor.md`) -> Agent `model-router:builder` at same effort. Wait for quota only if both subscription + pool fail. Details/raw commands: `credits-seat.md`.

## Reviewer C on credits (fable-review.py)

Every fresh-Claude review seat (Phase 3 Reviewer C, re-reviews, Lane B, xhigh parallel review, fallback rows, Lead reviewer, fresh-Claude Phase 1b `--plan-file`) runs FIRST on `scripts/fable-review.py` (**Opus 5.6 default** over plain Messages API on Anthropic plan credits; pass `--model claude-fable-5-2` only if explicitly pinned; works from T3, VS Code, and plain terminal; excluded work allowed).

- **Attempt order (once per step, advance on failure, never loop):**
  1. `fable-review.py` (diff or `--plan-file`, default `claude-opus-5-6`) if eligible ("Use it when"). Exit `2` sent nothing (fix arg/path/pool error once, else advance); exit `3`/`4` or ineligible -> advance.
  2. Plain terminal / scheduled task with usable pool only (T3/VS Code/desktop skip): `pool/claude-opus-5-6` (client: `client-<slug>/claude-opus-5-6`, haiku mapping on the same prefix) headless per `credits-seat.md` "Raw command" (own-work rule allows borrowing another `client-<slug>: usable` only for JC's own tooling with all content under `own-work-roots.txt`).
  2b. **In T3 Code (updated JC 2026-12-22):** rotate `claude-opus-5-6` across all eligible Claude Max accounts (`t3-pick-login.py --exclude <tried>` + client isolation + Gate D8 SHA-256 no-write check; `t3-code.md`).
  3. Subscription fallback: Agent `model-router:reviewer` (Opus 5.6). Optional `--model claude-fable-5-2` only on explicit pin or Opus 5.6 safeguard false-positive.
  - Phase 1b requires COMPLETE (any PARTIAL sends FULL plan to next step; scoped `PARTIAL:` is code review only).
- **Use it when:** read-only suffices (smoke gate already ran tests), diff+spec (or plan+spec) <= 400k chars; non-git runs in folder mode (`--plan-file` or `--diff-file` from pre-edit backups). Needs Bash commands or lacks non-git backup -> Agent seat.
- **Adapt spec (`<scratch>/fabstra-review-<name>.md`):** read-only tools only (`read_file`, `grep`, `list_files`, no Bash). Drop `<turn_budget>`, remove Bash/save/probe/`git show` lines (overwrite -> `"return the report as your final message"`; paste needed base evidence — if it cannot be pasted, take the Agent seat; with `--diff-file` say diff is in `<diff>` block). Plan mode: `<scratch>/fabstra-design-<name>-plan.md` holds plan + blueprints verbatim.
- **Commands** (background Bash, `timeout: 1800000`, always `--no-fallback`, so a refusal never swaps the reviewer model):
  - Code review: `python "$MODEL_ROUTER_HOME/scripts/fable-review.py (maintainer's machine only - not shipped)" --repo <project> (--range <base>..HEAD | --working | --diff-file <scratch>/fabstra-review-<name>.diff) --spec-file <scratch>/fabstra-review-<name>.md --effort <high|xhigh> --out <scratch>/fabstra-review-findings-fable.md --no-fallback`
  - Design gate: `python "$MODEL_ROUTER_HOME/scripts/fable-review.py (maintainer's machine only - not shipped)" --repo <project> --plan-file <scratch>/fabstra-design-<name>-plan.md --spec-file <scratch>/fabstra-design-<name>.md --effort <high|xhigh> --out <scratch>/fabstra-design-findings-fable.md --no-fallback`
- **Whose credits pay (JC 2026-11-28):** Never put Client A under Client B. Default `pool` for own/cross-client; `--pool client-<slug>` for client (omitting `--pool`/`--account` auto-matches `accounts.json` `pool_roots` ONLY when every content input — incl. attached transcript working folders for `fable-consult.py` — sits under those roots, else `pool`, printed on stderr). `--own-work` allows borrowing client pool ONLY for JC's own tooling when every content input sits under `~/.claude-credits/own-work-roots.txt` (never client/cross-client; write spec/diff/plan/`--files` under `<repo>/.fabstra/scratch/`, never session scratchpad; `own-work-roots.txt` never lists Temp, scratchpad, home, or any folder containing client work).
- **Folder mode diff (non-git):** from project root, forward-slash paths: `git -c core.autocrlf=false -c core.safecrlf=false diff --no-index --no-color --no-ext-diff --src-prefix=a/ --dst-prefix=b/ -- <rel>.bak-<tag> <rel>` (exit 1=diff, 0=unchanged, other/stderr -> Agent seat; new file: `-- /dev/null <rel>`; deleted: name in spec); concatenate to `<scratch>/fabstra-review-<name>.diff`. Key-shaped string exits 2 -> Agent seat.
- **Outcomes & cost:** `0 COMPLETE` counts as Agent seat; `0 PARTIAL` counts + sends `PARTIAL:` parts (or full if vague; always full for gate) to next step; `3` INCOMPLETE / `4` API or dry -> next step; `2` bad arg / >400k / no account -> per attempt order. `--max-usd` default $6 (tools wrap at 70%). Log footer `account:` + `est. cost:`: `review seat: Reviewer C via fable-review (account <id>, $<est>)` (+ `borrowed; asked pool <X>` if present; gate: `design gate: fresh Opus 5.6 via fable-review, mode: plan (account <id>, $<est>)`).

## Phase 1b launch - DESIGN REVIEW (GPT-6.3 Astra before any builder)

Mandatory for real builds. Write `<scratch>/fabstra-design-<name>.md` (carrying stack rules), launch read-only block in "Standing fast window: reviews" (`--model gpt-6.3-astra`, effort per rubric) -> `<scratch>/fabstra-design-<name>-findings.md`. Fallbacks: that section + "Reviewer fallback" (fresh Opus 5.6 uses `fable-review.py --plan-file` first). Launch plan-mode Gemini consult in the same message (`pro-consult.md`). Do not launch builders while waiting; draft Phase 3 review skeleton, smoke-gate command, and logbook.

## Phase 3 launch - ADVERSARIAL REVIEW (GPT-6.3 Astra or fresh Opus 5.6)

Mandatory for real builds (skip only for small changes, logged). Pairing rule (`phases.md`):
- Claude/Gemini built -> Reviewer A (`gpt-6.3-astra`), + Reviewer C in parallel on xhigh rows (never G/AG on Gemini-built).
- Codex built -> Reviewer C (fresh Opus 5.6; never Astra/Dot/Web self-review).
- Mixed build -> partitioned: Reviewer A on BUILDER tasks, Reviewer C on CODEX tasks + all seams (xhigh row: Reviewer C also covers BUILDER tasks).
- Contained change -> Claude built: Astra `high`; Codex built: Reviewer C `high`; no second seat.

Launch round-1 Reviewer G (non-Gemini scopes of real builds, `pro-consult.md`; T3 AG-first per `t3-code.md`) in the same message; skip/failure never blocks.

- **Reviewer A (Codex transport):** write `<scratch>/fabstra-review-<name>.md` (diff + callers front-loaded, `specs.md`) and run read-only block in "Standing fast window: reviews" (`--model gpt-6.3-astra`) -> `<scratch>/fabstra-review-<name>-findings.md`.
- **Reviewer A on alternate home (fallback):** for non-quota, non-model-rejection failure (launch/stream failure, Reconnecting 5/5, hang past wait), relaunch once read-only on alternate home with `--fresh`. Fails to start there too -> "Transport failure" row (fresh Opus 5.6; Lane B keeps Reviewer C).
- **Model evidence:** Log scope, requested model, observed model from trusted metadata (label missing metadata unverified), outcome. Never mislabel an alternate reviewer. Web/Dot never satisfy native review.
- **Reviewer C Agent fallback (step 3):** `subagent_type: "model-router:reviewer"`, `effort: "high"` (`"xhigh"` on xhigh-six), prompt = review spec verbatim (no session context pasted; log as same-family if replacing GPT seat).
