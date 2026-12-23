# FabStra in T3 Code - seats, login overflow and Antigravity

Contents: When this file applies; Lane N - Neon Lead / Orchestrator in T3; Seat map in T3; Claude login overflow; Antigravity in T3; Delegate reviewers are not read-only; Privacy; Credits in T3; Replies in T3

Reached from: fabstra SKILL.md - at run start, when `CLAUDE_CODE_ENTRYPOINT=t3-code` or the `t3-code` MCP server (`orchestrator_capabilities`) is present.

Related: Crew/hops/write-probe/Reviewer fallback/credits seats -> `transport.md` (this file adds T3 rungs only). Gemini seats & parked `agy` -> `pro-consult.md`. Report/asks -> `decision-page.md`. History/probes -> `archive/2026-12-04-t3-code-history.md`.

## When this file applies

- Detect T3 once at run start via `CLAUDE_CODE_ENTRYPOINT=t3-code` (Claude sessions) or `t3-code` MCP `orchestrator_capabilities` (Antigravity / Neon sessions); log `surface=t3`. Outside T3 nothing here applies.
- **Claude Opus 5.6 (`claude-opus-5-6`, `high` default)** is JC's primary daily-driver session model in T3 (updated 2026-12-22; 2× holiday limits through `2027-01-03` 4pm PT). **Gemini 4 Neon (`gemini-4-neon`, `high`, Lane N)** leads only when JC asks, for business workflows (`AutomationBench` #1), or when every allowed Claude login is capped. Unchanged in T3: modes, gate seat rubric, efforts, pairing rule (`phases.md`), excluded categories (`SKILL.md`), hop rules & Reviewer fallback (`transport.md`), logbook (`phases.md`), credits rules outside T3, and Lane B apart from its Astra build route below.

## Primary Claude Opus 5.6 & Lane N (Neon Lead) in T3

JC 2026-12-22: **Claude Opus 5.6 (`claude-opus-5-6`, `high` default / `medium` routine / `xhigh` only for xhigh-six work or after a second miss)** across JC's direct Claude Max/Team logins is the primary main agent, default builder (all builds & UI), and primary Claude reviewer/consult model (beats Fable 5.2 at half the price; 2× holiday limits through `2027-01-03`). **Gemini 4 Neon (`gemini-4-neon` `high` on 3-tier Antigravity pool: `<antigravity-ultra-primary>` 20x -> `<antigravity-ultra-secondary>` 5x -> `antigravity` Pro)** leads Lane N on those three triggers only.

- **Main thread setup:** Direct Claude Max/Team -> `claude-opus-5-6` (`effort: "high"`), `Full access`. Antigravity Lane N threads -> `<antigravity-ultra-primary>` -> `gemini-4-neon` (`thought_level: "high"`), `Full access`.
- **Mode switch:** 2+ independent tasks or excluded category -> Orchestrate mode with Opus builders (`phases.md`; edits are delegated, bar the 1-line fix `SKILL.md` allows); below -> Lead mode (`lead-mode.md`), where the Opus lead builds an everyday fix itself. A Neon thread above the threshold uses HQ Mode (below) while an allowed Claude login is free, and orchestrates itself only when all are capped. Crew benchmark (2026-12-22), two hard builds: Opus lead + Opus builders 86.5, Opus alone 84.8, Neon lead + Opus builders 75.2; everyday jobs all scored 100.
- **4-role split (updated JC 2026-12-22):** (1) **Claude Opus 5.6 (`high`; `medium` routine; `xhigh` only for xhigh-six work or after a second miss)** is primary main lead, default builder (all code & UI `design-pass`), and primary Claude reviewer/consult model (`fable-review.py` / `fable-consult.py` default `claude-opus-5-6`; `claude-fable-5-2` optional explicit pin); **Sonnet 5.6 (`medium`)** handles high-volume routine work; (2) **Native Codex `gpt-6.3-astra`** (`high`; `xhigh` on xhigh-six) is **strictly for cross-family review** (Gate 1b + Phase 3 Reviewer A on Claude/Gemini code) and Codex overflow/explicit asks; (3) **Gemini 4 Neon (`high`) + Gemini Helium (`gemini-helium` on Ultra 20x/5x)** handle optimize/refactor builds (Antigravity builder (c)), business workflows, Antigravity failover, parallel read-only scans, bug hunts, long-doc/video sweeps, quick/fix checks, and low-risk mechanical chores; (4) **Gemini 4 Carbon (`high`, never `xhigh`)** runs on expiring `opencode` Ultra bonus (`google-ai-plan/gemini-4-carbon`, while the bonus lasts) as advisory co-reviewer/spare. Native Antigravity `/swarm` stays **on-demand only** in T3.
- **Opus 5.6 advisor in Neon threads (no Claude JSONL transcript; `fable-consult.py` exits 2 without `CLAUDE_CODE_SESSION_ID`):** invoke `python $MODEL_ROUTER_HOME/scripts/fable-consult.py (maintainer's machine only - not shipped) --no-transcript --files <paths> --brief "<decision, constraints, options>"` (runs Opus 5.6 by default; add `--pool client-<slug>` on client work; `--effort medium|high`; `--model claude-fable-5-2` only if pinned).
- **Harness translation (no Claude `Agent` tool in Antigravity):**
  - **Claude builders (primary):** run `t3-pick-login.py --current <session instance id>` (non-Claude id enters overflow cleanly with all money/privacy checks; pass `--only` for client-dedicated seat), then `delegate_task` with `target: {providerInstanceId: <picked>, model: "claude-opus-5-6", options: {effort: <tier>}}`, `role: "implementation"`, `runtimeMode: "full-access"`.
  - **Design (`design-pass`, JC 2026-12-22):** Route UI design & frontend builds (client & own repos, `affectUI Pro` first on React 19) to **Claude Opus 5.6 (`high`)** on verified direct Claude login (`t3-pick-login.py`). Overflow / backup: **`gpt-6.3-astra` (`high`)** on authorized native Codex (mandatory 6-step Zero-Trust check). **Neon (`high`) / Sonnet 5.6 (`medium`)** for tiny `EXISTING`/`INHERIT` tweaks + round-1 screenshot QA.
  - **HQ Mode — Silent Opus 5.6 Orchestrator:** For big or risky builds (2+ independent tasks or an excluded category) or PR-watch runs from a Neon thread, delegate 1 Claude Opus 5.6 (`high`, `full-access`) child on a verified login to run native FabStra Lane A silently (builders, `.fabstra/RUN.md`, `watch_pull_request`), returning only for user decisions, hard blockers, or ship sign-off. Never set `isolation: "worktree"` on roots with >8 repos.
  - **Gate 1b & Phase 3 Reviews stay read-only CLI:** never replace with unrestricted `delegate_task`. Astra via `codex-fast-home` + read-only `codex-companion.mjs`; fresh Opus 5.6 via `fable-review.py` (`transport.md`).
- **Pairing rule:** Claude/Gemini/Antigravity builds -> native `gpt-6.3-astra` at rubric effort (+ fresh Opus 5.6 on xhigh rows). Codex-built -> fresh **Opus 5.6** (`fable-review.py --no-fallback`). Split mixed work per `phases.md`. No G/AG on Gemini changes; no Dot/Web substitute (eligible Dot advisory: `pro-consult.md` Trigger e).
- **Main failover:** Direct Claude Max/Team `claude-opus-5-6` (`t3-pick-login.py` rotation) -> `<antigravity-ultra-primary>` (`gemini-4-neon`) -> `<antigravity-ultra-secondary>` -> `opencode` (`google-ai-plan/gemini-4-neon`, while the bonus lasts) -> `antigravity` Pro. All share `.fabstra/RUN.md`.

**T3 delegate basics:**
- Call `orchestrator_capabilities` once per run before first `delegate_task`; log instance ids (`inheritedProviderInstanceId` = session id). Effort in `target.options`: Claude `effort`, Codex `reasoningEffort`, Antigravity `thought_level` (always pass model & effort).
- **Full access (JC 2026-11-25):** Children inherit parent `runtimeMode` and cannot exceed it; Antigravity child in `auto` prompts on every read. Pass `runtimeMode: "full-access"` on Antigravity `delegate_task` and `t3_thread_launch`/`create_threads` (read-only seats may omit it to inherit a full-access parent; NEVER pass `"approval-required"` on read-only reviews — enforce read-only via brief + Gate D8 SHA-256 check). If parent thread is not `full-access`, launch no Antigravity seat: tell JC once to switch thread to Full access and route to non-Antigravity spare meanwhile.
- **Lane B Astra build (JC 2026-12-03):** `delegate_task` (`runtimeMode: "full-access"`) to instance of `codex-fast-home build` ONLY on `full-access` threads; otherwise native companion `task --write` on that home (`lane-b.md` part 2; exit 3 -> Astra quota spent -> Claude builders).
- Children receive `task` only (no parent history, no secrets). Outside worktree: absolute paths + explicit `cd`. Inside worktree: relative paths (or `t3_worktree_status` path — absolute live paths defeat isolation). Multi-repo worktree launches name their repos explicitly (`workspaceStrategy.repositories` or UI picker); roots >8 repos (multi-repo workspace roots) default to 0 repos on `isolation: "worktree"` — never rely on it there. Logbook in worktree: multi-repo plain folders symlink root `.env`, `.claude/`, docs, and `.fabstra/RUN*.md` into every worktree (shared files, never restored by rewind); single-repo projects (own `.git` at the root) gitignore `.fabstra`, so write logbook by absolute path to main checkout's `.fabstra/`.
- Completion wakes parent: never poll (`task_status` only after wake), never sleep; `task_cancel` unneeded children; all children finish before session ends (rule 4).
- **Codex instances (JC 2026-12-09):** `codex-business` = `.codex-biz`, any extra fast-pin home = its own instance, `codex` = `~/.codex` (Pro pool + `.codex-pro` pick; `spark` lives on `.codex-pro` only). **Never hard-code an instance:** run `codex-fast-home build` (or `peek`) and use the matching instance. **Through 2026-12-31**, on the Business instances (`codex-business` and any other Business home), also pass `serviceTier: "priority"`: without it about 1 in 4 T3 children ran at normal speed (15-23 Dec logs), and fast costs no extra there until then (`quota.md`). It changes speed only, not which model gets the work. Quota error from child ("usage limit", "out of credits") -> `quota.md` skip-file line -> next picker instance (exit 3 -> Claude builders). Codex children run `danger-full-access` (never read-only), so Astra gates/reviews stay on read-only CLI. `max`/`ultra` efforts are unused unless pinned by user.

## Seat map in T3

Primary paths/hops/fallbacks in `transport.md` stay unchanged; T3 adds only these rungs (gate D6):

| Seat | Primary route in T3 | T3 delegate route (when) | Notes |
|---|---|---|---|
| Claude builders | `model-router:builder` on this login, effort by tier | another Claude login (Claude login overflow) | no credits-pool build seat in T3 |
| Fresh-Claude seats (Reviewer C, gate fallback, Lead reviewer) | `fable-review.py` (Opus 5.6 default) on plan credits first (non-git: folder mode `--diff-file` or `--plan-file`), then **rotate `claude-opus-5-6` across all eligible Claude Max accounts** (`t3-pick-login.py --exclude <tried>` + client isolation + SHA-256 no-write check), then `model-router:reviewer` (Opus 5.6) | T3 `delegate_task` (`claude-opus-5-6`, read-only brief + SHA-256 no-write check) rotating across eligible Max logins | `claude-fable-5-2` optional explicit pin or safeguard fallback |
| Gate seat, Reviewer A (`gpt-6.3-astra`) | unchanged: `transport.md` full ladder + alternate home | none | T3 Codex child is not read-only |
| Codex-side builder | Codex companion CLI (`spark` on `.codex-pro` only) | single-seat delegate child when companion fails to start (below) | Codex-built -> fresh Opus 5.6 reviews |
| Gemini seats | **OpenCode Ultra bonus first** (while the bonus lasts, `opencode` + `google-ai-plan/*` only), then Antigravity (`antigravity` Pro -> `<antigravity-ultra-secondary>` -> `<antigravity-ultra-primary>`); fast parallel scans & scoped mechanical workers on `gemini-helium` (Ultra 20x/5x) | `opencode` (`google-ai-plan/gemini-4-neon` / `gemini-4-carbon`) overflow builds + Antigravity builder / Helium workers | `geminipro` = backup; Reviewer G on it only on "Paid Reviewer G in T3"; NEVER `google/*` on `opencode` (bills `GEMINI_API_KEY`) |
| Lane B | Astra build: "Lane B Astra build" above; fresh Opus 5.6 per `lane-b.md` | Astra build itself | T3 overflow never applies inside it |

**Codex delegate hop (gate D6):** Hop target ONLY when companion fails to start a Codex BUILD (not quota — quota follows `transport.md` Model pins). Single-seat child (1 hard/contract task, no children, omit parent clauses), `gpt-6.3-astra`, `reasoningEffort` per rubric (always passed — T3 default is `medium`), following `codex-fast-home build` rotation (each child counts as its home in tried-pairs). Run `transport.md` Codex write probe on that instance first (lead verifies probe file content, logs per-home verdict, deletes file). Failed probe: write denial (`EPERM`/sandboxed) -> hop rule 7 (Claude builders); quota -> hop rule 1; model rejection -> hop rules 2-3.

**Family follows the model, not the transport:** Antigravity Gemini = Gemini family; Antigravity Claude = Claude family (all repos — own & client, approved JC 2026-12-21).

## Claude login overflow

JC 2026-11-22: overflow when current login is near limit. Targets: JC's personal Max/Pro logins (never extra usage) and Team premium seats under 90% of capped pay-as-you-go (never uncapped, refused if org pushed settings). Never Enterprise. Envelope: default T3 profile (`~/.t3`) only (never `T3CODE_HOME`/`--base-dir`; fails closed).

**Single login** (no `~/.claude-slots/rotation.json` or picker): read `oauthAccount.hasExtraUsageEnabled` in current `.claude.json` (`false` -> Agent seat; else no-Claude order; log `picker: skipped (single login) extra_usage=<off|not-off>`).

**Per build wave:**
1. Once: `timeout 150 python ~/bin/claude-usage.py > <scratch>/usage-<wave>.json` (a timeout or empty file makes the picker exit 2).
2. Before each Claude builder launch: `python "<plugin root>/scripts/t3-pick-login.py" --current <session instance id> --usage-json <scratch>/usage-<wave>.json --launch-root <T3 project root> --only "id1,id2" --threshold 90 --json`. `--only` = instances supporting model+effort (comma-separated, no spaces). `--launch-root` = `t3_project_read` workspace root (never set worktree isolation on overflow delegate).

**Interface** (read-only, offline, prints no secrets/emails/amounts): required `--current`, `--usage-json`, `--launch-root`; optional `--only` (never restricts current), `--exclude` (comma-separated tried/rate-limited ids, incl. `--current` to force overflow), `--threshold` (default 90), path overrides (`--slots-dir`, `--main-home`, `--t3-settings`, `--t3-runtime`; `--now` is for tests only). Picks current if verified, not limited, and <threshold (unknown counts as under); else lowest known use passing all checks (ties/all-unknown -> rotation order). Built-in `claudeAgent` is never a candidate.

**Refusal checks** (never overridden; undecidable refuses; `*` = all refused):

| Reason | Refused because |
|---|---|
| `no-home...` | absent, disabled, built-in, wrong driver, or missing/shared/ambiguous home |
| `identity-mismatch`, `unreadable:...` | account mismatch vs `rotation.json` or unreadable `.claude.json` |
| `org:...` | not Max, Pro, or Team (Enterprise/missing/unknown) |
| `money:extra-usage` | Max/Pro with extra usage on or unknown |
| `money:team-...` | Team seat uncapped (`uncapped`), >=90% cap (`cap`), unknown spend/windows or disagreeing rows (`unknown`), or usage >30m old/future (`stale-usage`) |
| `privacy:remote-settings.json...`, `privacy:managed-settings.json` | org pushed settings (or Team cache absent/>24h old/future) |
| `privacy:<file>:<name>`, `privacy:t3-instance:...`, `privacy:process-env` | telemetry, API key/token, base URL, proxy, key helper, launch override, or `CLAUDE_CONFIG_DIR` set |
| `privacy:hooks:...`, `privacy:http-hook:...` | hooks differ from main login or any `http` hook |
| `privacy:launch-root...` | launch root missing or `.claude/settings*.json` fails env/hook checks |
| `privacy:t3-home`, `privacy:t3-policy`, `privacy:cc-managed` | `T3CODE_HOME` set, or T3/CC managed policy exists/unverifiable |
| `limited`, `limits:malformed` | `limits.json` active limit or malformed |
| `near-limit` | known use >= threshold |

Built-in login with `CLAUDE_CONFIG_DIR` set is refused too (`current_verified: false`, `no-home:envelope`, `privacy:process-env`).

**Accepted limits (JC 2026-11-22):** (1) current-login Agent seat uses lead's own env/hooks (global privacy refusal blocks overflow only); (2) slot credentials trusted to match `.claude.json`; (3) main-identical + plugin hooks trusted; (4) server settings pushed after cache read aren't seen; (5) usage snapshot up to 30m old (monthly cap bounds spend).

**Output (`--json`):** `instance`, `reason`, `used`, `current_verified`, `current_extra_usage` (`off|on|unknown`), `current_reason`, `refused`. Exit `0` picked, `3` none usable, `2` bad input/error.

**Lead actions:**
- `current-ok` / `current-unknown` -> Agent seat; log reason.
- Worktree thread or unknown start dir -> no overflow (Agent seat if `current_verified` + `current_extra_usage: "off"` + not `limited`/`limits:malformed`, else no-Claude order).
- `overflow` -> `delegate_task` (`target: {providerInstanceId: <picked>, model: <m>, options: {effort: <e>}}` — Gate N3: `claude-opus-5-6` at tier effort, Sonnet max pin -> `claude-sonnet-5-6` at `max`, user effort pins carry through; `role: "implementation"`, builder spec opening with `"You are a delegated FabStra build seat (model-router:builder rules): follow this spec, start no orchestration flow."` + absolute path + `cd`). Log `seat=t3-delegate instance=<id> model=<m> effort=<e> reason=<reason> used=<pct>`.
- Exit `3` -> Agent seat ONLY when `current_verified: true`, `current_extra_usage: "off"`, AND `current_reason: "near-limit"` (never `limited`/`limits:malformed`); else **no-Claude order** (Codex if tier allows -> Antigravity builder case b -> wait for quota).
- Exit `2` -> fail closed, fix input (usually re-run usage helper), retry once; second exit `2` -> no-Claude order; log error.

**Opus 5.6 Claude Max rotation (updated JC 2026-12-22):** When `claude-opus-5-6` hits rate limit / 429 / weekly cap or `fable-review.py` is dry/failed in T3, rotate `claude-opus-5-6` across every eligible Claude Max login (`<claude-max-1>`, `<claude-max-2>`, other enabled Max logins, then eligible capped Team logins if permitted) via `t3-pick-login.py --exclude <failed_ids>` (pass `--only` for client isolation; on own repos rotate across all eligible Max accounts), with `"Read-only review. Do not edit, create, or delete any file."` + Gate D8 SHA-256 no-write check. Use `claude-fable-5-2` only if explicitly pinned or if an Opus 5.6 safeguard false-positives.

**Scopes:** Money rule (gate D1) places Claude build seats + Fable overflow reviews (if `current_extra_usage != off`, note once in report line 4). Privacy scope (gate D2): child's `cd` does not reload repo `.claude/settings*.json`.

## Antigravity in T3

JC 2026-11-22: "Reviews + builds, everywhere" (client repos included; Google consumer terms & training risks accepted).

- **4-pool Gemini split (while the bonus lasts):**
  - `opencode` (**Google AI Ultra 30-day pilot bonus, `<google-ultra-email>`, while the bonus lasts**): separate `peruserquota` bucket. **Spend first** for Reviewer AG (round 1), Gemini plan mode, report checks, consults, proactive Carbon (`high`, never `xhigh`) co-reviews/escalations (`google-ai-plan/gemini-4-carbon`), bonus quick/fix checks (`google-ai-plan/gemini-4-hydrogen` until `google-ai-plan/gemini-helium` lands), and overflow Neon/Carbon builds (`full-access`). **Strict prefix:** ONLY `google-ai-plan/*` — **never** `google/*` (including `google/gemini-helium`, bills `GEMINI_API_KEY`) and never `opencode/*` free models unless asked. Gemini family + SHA-256 no-write check on advisory seats. On quota/auth error or after the bonus ends: log `gemini pool switch opencode -> antigravity` and fall back to Antigravity.
  - `<antigravity-ultra-primary>` (**Ultra 20x**): primary Lane N main threads (`gemini-4-neon` `high`), fast `gemini-helium` parallel workers/quick-checks, `/swarm`, `/boost`, hard named builds.
  - `<antigravity-ultra-secondary>` (**Ultra 5x**): secondary Ultra failover (incl. `gemini-helium`).
  - `antigravity` (**Pro**): fallback sidecar pool (Reviewer AG, screenshot audits, quick/fix checks, `/run-workflow`, Ultra overflow).
  - Keep **AI Credit Overages = Never** on all 3 accounts. When any pool hits a 5h/daily limit or >=80% weekly, fail over down the ladder before paid fallback: sidecars `opencode` -> `antigravity` -> `<antigravity-ultra-secondary>` -> `<antigravity-ultra-primary>` -> paid `geminipro` (tries `GEMINI_API_KEY`, retries once with vaulted `GEMINI_CREDITS_ULTRA_API` on 429/402); main threads `<antigravity-ultra-primary>` -> `<antigravity-ultra-secondary>` -> `opencode` -> `antigravity`. Log `antigravity account switch <from> -> <to>` or `gemini pool switch <from> -> <to>`.
- **Route:** T3 `delegate_task` only (never `agy -p`, never CLIProxyAPI antigravity).
- **Models:** `gemini-4-neon` (`thought_level`: `low|medium|high|xhigh`, default `high`), `gemini-4-carbon` (default `high`, never `xhigh`), **`gemini-helium`** (`low|medium|high|xhigh`, default `high`, live on Ultra 20x/5x as of 2026-12-20; supersedes Hydrogen), `gemini-4-hydrogen` (`low..xhigh`, fallback on `opencode`/`antigravity` Pro until Helium lands there), `gemini-pro-orchestrator-neon` (Orchestrator Neon). Never `gemini-4-argon` or `gemini-3.8-flash` (removed 2026-11-30).
- **Antigravity Claude bucket (`claude-opus-5-5` `high`, `claude-sonnet-5-5`, updated JC 2026-12-22):** Still exposes 5.5 only on Google Ultra (`<antigravity-ultra-primary>` -> `<antigravity-ultra-secondary>`, separate quota from Gemini). Hold it as overflow/backup until Google Ultra upgrades its catalog to 5.6; route primary 5.6 work to verified direct Claude Max/Team logins first (2× holiday limits through `2027-01-03`).
- **Round check first (JC 2026-11-23):** Reviewer AG, "Paid Reviewer G in T3", and their skip logs apply to **round 1 of a real build only**; later rounds launch only Reviewer G as stand-in (case 3), never AG.
- **Reviewer AG:** Reads repo in place (no secrets in `task`) as round-1 Neon co-reviewer for non-Gemini scopes of real builds (any repo). Skips: `no gemini`, excluded-category builds, Gemini-built work. Advisory (lead confirms items; never blocks). `gemini-4-neon` `high`; spare `gemini-4-carbon` `high` on quota/limit/removed (runs before paid `geminipro` Carbon). Wrap with Gate D8 no-write check.
- **UI review screenshots (JC 2026-11-26):** For user-facing surfaces, open changed screens on fixture/test data only (never live client data) in a background tab, capture via browser-harness `capture_screenshot("<scratch>/shot-<screen>.png", full=True)`, pass absolute paths in Reviewer AG's `task` to report clipped text/overflow/misalignment. If AG skipped or outside T3: `gemini-api analyze -m gemini-4-neon -i <png> "<scope>"` (own/test pages only). Add `shots=<n>` before `leads=`; after 10 UI reviews compare `real/leads` vs non-screenshot UI reviews observationally.
- **Paid Reviewer G in T3 (`pro-consult.md`):** Launches ONLY when: (1) excluded-category build; (2) xhigh row; (3) Astra cooling on all eligible homes (stand-in / fallback row needing Neon/Carbon); (4) AG produced no answer (cap, quota/limit on all spares, failure, empty, or >1,200 s). Cases 1-3 launch with review seats; case 4 launches when AG ends and the round waits for G's answer, skip, or failure. Otherwise log `seat=gemini mode=review skipped: t3 antigravity-first leads=0 real=0`.
- **Every other Gemini seat goes to Antigravity first (JC 2026-11-25, Helium 2026-12-19):** Plan mode, report check, Helium/Hydrogen quick & fix checks, and Gemini consults go to OpenCode `google-ai-plan/*` / Antigravity `delegate_task` first (`"Answer in text. Do not edit, create or delete any file."`, `full-access`, Gate D8 no-write check).
  - Models: `gemini-4-neon` `high` (plan/report/consult; spare `gemini-4-carbon` `high`, stops there); `gemini-helium` on Ultra 20x/5x (or `google-ai-plan/gemini-4-hydrogen` on `opencode` / `gemini-4-hydrogen` `medium` on Pro; spare `gemini-4-hydrogen` `medium` -> Neon `medium`) for quick/fix checks. Log switches `antigravity pool switch <from> -> <to>`.
  - Backup (paid API only, single form for all): `GEMINIPRO_API_PRIMARY=1 GEMINIPRO_NEON_APP=0 GEMINIPRO_NEON_THINKING=medium geminipro <run-slug> <name> --json --model gemini-neon --brief-file <scratch>/gemini-<name>.md` (exit 4 stops — no Carbon relaunch). Runs ONLY when thread isn't `full-access`, all spares limited/removed, weekly Gemini bar >=90%, cap reached, or >1,200 s. Log `agy-first fallback=<reason>` before `leads=`.
  - Cap: **8 dispatches/run (spare hops included)**, separate from AG's 6. Log `seat=agy-gemini-t3 mode=<plan|report|consult|quick|fix> dispatch=<k>/8` before, `seat=agy-gemini-t3 mode=<mode> model=<m> level=<l> leads=<n> real=<m>` after.
- **Antigravity builder:** `gemini-pro-orchestrator-neon` (spare `gemini-4-carbon` `high` -> `gemini-4-neon` `high` on quota, limit, or model-removed/not-found errors). Builds: (a) tasks JC names; (b) in Claude-led T3 sessions, default contract/mechanical tasks on own repos and picker no-Claude order (in Lane N, default builds go to Claude/Codex first to protect shared Neon quota); (c) every optimize or refactor job, rule below.
  - **Optimize/refactor (c) (JC 2026-12-23):** the job keeps behaviour the same and makes code faster, smaller or cleaner. `gemini-4-neon` `high` builds it at any tier, in every repo where Gemini is allowed; a small one-file edit stays with the lead. The lead fixes the yardstick before the first edit: a repeatable before number for speed or size, or passing tests around the touched code for a refactor (none exist: write them first as their own task). Put in the brief: "Measure first, then fix the biggest cause. Keep a change only if it is clearly better on that measure and every test passes. Report the numbers before and after." The lead re-runs the measure and the tests itself. Second miss on one job -> `model-router:builder` `high`. The xhigh six stay on Opus 5.6 unless JC names the job. Why the yardstick: in the 2026-12-22 crew benchmark Neon alone scored 65-70 on two hard optimizer jobs against Opus's 82-87, came within 4 points in about half the time on easier ones, and passed its one refactor trial (2026-12-23: 94 tests and 1,000 hidden before/after cases matched).
  - Other hard-tier & critical-path tasks stay on `model-router:builder` unless JC names them (named hard task runs `gemini-4-neon` `high`, spare `gemini-4-carbon` `high` on the same errors). All models limited -> `model-router:builder` at tier effort (`seat=antigravity-builder fallback=claude`), or next no-Claude step.
  - Spec MUST name every existing caller & stored-data format to preserve, explicitly forbid editing existing tests (report clashes instead), carry absolute paths + `verify-rule.md`. Never on `no gemini` (gate N1: check BEFORE sending any task text or repo path) or excluded/hard unless named (hard (c) jobs are allowed).
  - UI surface: spec names absolute path `~/.claude/skills/design-pass/references/gemini-frontend-design.md` (design-pass block/brand rules win on conflict).
  - Review (gate D7): native `gpt-6.3-astra` (+ fresh Opus 5.6 on xhigh); Astra unavailable -> fresh Opus 5.6. Never G/AG (nor G stand-in). Mixed builds: 1 owner per task + seam owner. Log `seat=antigravity-builder model=<m> level=<l> reason=<named|default|optimize|overflow>`.
- **Pools & caps:** Each Antigravity account has 1 shared Gemini pool (5h + weekly) plus a separate Claude & GPT pool (Ultra Claude bucket approved across ALL repos own & client per JC 2026-12-21; GPT pool remains own non-client repos only). At >=80% weekly Gemini bar, stop default-routed builds on that account and fail over. Caps: Reviewer AG **6 dispatches/run (spare hops included)** (`seat=agyseat-t3 dispatch=<k>/6`; 7th -> `seat=agyseat-t3 skipped: cap`; answers `seat=agyseat-t3 model=<m> level=<l> leads=<n> real=<m>`). Keep `leads=<n> real=<n>` as last words on every Gemini record line so `gemini-hitrate.py` scores it.

## Delegate reviewers are not read-only

Gate D8. T3 children run unrestricted, so advisory delegates never replace a tool-restricted seat. Best-effort no-write check around each:
1. Pre-launch: SHA-256 every file under repo (`path + content`; skip `.git/` and `node_modules/`; INCLUDE `.fabstra/`).
2. List expected writes (lead's own logbook entries + active sibling logbooks).
3. Post-land: re-hash, diff added/removed/changed, subtract expected writes.
4. Any unexpected change: log `unattributed change during Reviewer AG: <paths>` + show in report line 4 (attribute only with transcript write-call proof). Keep confirmed findings; preserve change (reverting needs JC go). Unexpected change in deliverable file -> re-run smoke gate + accountable reviewer covers changed files (gate N5). `.fabstra/` logbooks-only change -> report only. (Writes outside repo are undetectable.)

## Privacy

Best-effort (JC 2026-11-22): non-interactive T3 children auto-apply org-pushed settings without dialog (Team admins see usage metrics only; Enterprise can read transcripts via Compliance API). Every delegated Claude login must pass `t3-pick-login.py` checks; any T3 managed policy refuses all. Never forward login settings content. `claude-slots status` shows `ORG PUSHED SETTINGS` if a cache is non-empty.

## Credits in T3

- Fresh-Opus seats keep `fable-review.py` on plan credits FIRST in T3 (plain Messages API, not blocked by `t3-code`); consults keep `fable-consult.py`.
- Only Opus credits-pool BUILD seat (`claude -p` on 8318) and other plain-terminal-only `claude -p` seats are unavailable in T3 (subscription seats build). Never fake/strip `CLAUDE_CODE_ENTRYPOINT`. (Whether T3's built-in terminal counts as plain terminal is unverified.)

## Replies in T3

Short report (`decision-page.md`) holds; render status lines as 1 `html_render` card (theme variables, no outer background), choices via `AskUserQuestion` buttons. No Artifact.
