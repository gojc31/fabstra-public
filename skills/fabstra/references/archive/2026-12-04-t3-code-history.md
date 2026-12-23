# t3-code.md history

Moved word for word out of t3-code.md on 2026-12-04. The login picker's sections are the long form of what `scripts/t3-pick-login.py` enforces; its code rules where they differ.

## T3 sessions and probes

- T3 Code runs Claude Code through the Agent SDK; a T3 session has `CLAUDE_CODE_ENTRYPOINT=t3-code` (verified 2026-11-22). JC moved from VS Code to T3 Code on 2026-11-22.

- Probe 2026-11-22, Claude slot child (Haiku low on a second login): own `CLAUDE_CONFIG_DIR` slot home, entrypoint `t3-code`; the model-router plugin, fabstra skill and `model-router:builder` all loaded.

- Probe 2026-11-22, a Codex child (`gpt-6.2-sol` low, on the since-retired router profile): sandbox danger-full-access, not read-only; effort honoured. Codex instances (JC 2026-12-03): `codex-business` (home `.codex-biz`: agents `sol` / `terra` / `luna`) and `codex` (home `~/.codex`: `sol` / `terra` / `luna` on 2026-12-03); a child spawns only its home's agents, and `spark` lives on `.codex-pro` alone.

## Login picker: interface, checks, current login, overflow, known limits, output

**Interface** (read-only, no network, no subprocess, never prints a token, email, cap / spend amount or settings value):

| Flag | Meaning |
|---|---|
| `--current` (required) | the session's own instance id (`inheritedProviderInstanceId`, e.g. `claudeAgent`); ids here and in `rotation.json` must match `^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$` (else exit 2, value-free; bad T3 `providerInstances` keys are ignored) |
| `--usage-json` (required) | the wave's usage file; missing, unreadable or not a JSON list -> exit 2; the picker never runs the helper. Team seats read a row's `extra` (check 4) |
| `--threshold` | near-limit percent (default 90) |
| `--only` | candidate allowlist, applied BEFORE ranking; current is not affected |
| `--launch-root` (required) | the child's real start dir (step 2); missing -> exit 2 |
| `--slots-dir`, `--main-home`, `--t3-settings` | `~/.claude-slots` (`rotation.json`, `limits.json`), `~/.claude`, `~/.t3/userdata/settings.json` (`providerInstances`) |
| `--t3-runtime` | default `~/.t3/userdata/server-runtime.json` (only `managedPolicy` is read) |
| `--now` | timezone-aware ISO8601 (tests); naive or malformed -> exit 2 |

**Checks** (a login's first failing check is its `refused` reason; only not-found confirms absence, any other probe error fails closed):
1. `no-home` - instance absent, disabled, another driver, or home dir missing (strict resolve); undecidable whether the built-in shares the sibling `~/.claude.json` -> `no-home`. The built-in `claudeAgent` uses `--main-home`; ANY `config.homePath` key on it -> `no-home:envelope`. A non-built-in instance whose home resolves to the main home -> `no-home:ambiguous`. Two or more rotation ids (built-in included) whose homes are one directory, or cannot be compared -> `no-home:duplicate` for each (`no-home:ambiguous` still wins for a slot on the main home). The built-in is never a candidate (it inherits the T3 server's unseen env): `no-home:builtin`.
   - Then, candidates only: `privacy:t3-instance:<key>` - the T3 `providerInstances` entry sets a non-empty `environment`, `config.binaryPath` or `config.launchArgs` (`<key>` = the field); entry or `config` not an object -> `privacy:t3-instance:config`.
2. `identity-mismatch` - account email differs from (or is absent in) `rotation.json`'s for that instance; unreadable `.claude.json` -> `unreadable:.claude.json`.
3. `org:<label>` - `organizationType` not `claude_max`, `claude_pro` or exactly `claude_team`: `org:enterprise` (contains "enterprise"), `org:missing` (absent or null), else `org:unknown` (never echoed).
4. `money:extra-usage` - `hasExtraUsageEnabled` true, missing or not a bool. Team seats instead (`extra.enabled` untrusted) use only the slot's own row (`slot` = the home's folder name, home directly under `--slots-dir`, email = rotation's; other slots' rows are ignored, for `used` too), first failing: no such row with an `extra` object, or two disagreeing -> `money:team-unknown`; `cap` null or absent -> `money:team-uncapped`; `cap` not a finite number > 0 or `spent` not finite >= 0 -> `money:team-unknown`; `cap_reached` true -> `money:team-cap`, not exactly false -> `money:team-unknown`; `spent` >= 90% of `cap` (exact: `spent*10 >= cap*9`) -> `money:team-cap`; `5h` and `week` not both valid -> `money:team-unknown` (never the first unknown); usage file mtime over 30 min old or future -> `money:team-stale-usage`.
5. `privacy:<file>` - non-empty `remote-settings.json` or `managed-settings.json` in the home (`{}` passes). Team: `remote-settings.json` absent (never fetched) -> `privacy:remote-settings.json:absent`; its mtime over 24 h old, future or unreadable -> `privacy:remote-settings.json:stale`.
6. `privacy:<file>:<name>` - the home's `settings.json` / `settings.local.json` sets a gated env name (`GATED_ENV`: telemetry, API keys, tokens, their file descriptors, custom headers, base URLs, Bedrock / Vertex / Foundry, HTTP(S) proxy, `CLAUDE_CONFIG_DIR`; `OTEL_*`, `CLAUDE_CODE_MANAGED*`) or an `apiKeyHelper`, `otelHeadersHelper`, `awsAuthRefresh` or `awsCredentialExport` key; odd key names show as `OTEL_*` / `env`; `env` not an object -> `privacy:<file>:env`; unreadable -> `privacy:unreadable:<file>`.
7. `privacy:hooks:<file>` - the home's `hooks` differ (JSON-aware: `true` is not `1`) from the main login's same-named file.
8. `limited` - `limits.json` limits it until a later time (a malformed entry counts as limited: `limits:malformed`).
- Known used at or over the threshold -> `near-limit`.
- Global checks (every candidate refused, listed once as instance `*`): a gated name in the picker's own env -> `privacy:process-env` (`CLAUDE_CONFIG_DIR` exempt only for a slot current whose located home it names, as T3 sets it; always gated in settings env); `T3CODE_HOME` set -> `privacy:t3-home`; launch root not an absolute existing directory -> `privacy:launch-root:missing`; its `.claude/settings*.json` trips check 6 -> `privacy:launch-root:<file>:<name>` (unreadable: `privacy:launch-root:unreadable:<file>`), hooks unequal to the main home's -> `privacy:launch-root-hooks:<file>`; T3 policy (Privacy) -> `privacy:t3-policy`; Claude Code managed settings present or undeterminable (`C:\Program Files\ClaudeCode`, `C:\ProgramData\ClaudeCode`, `SOFTWARE\Policies\ClaudeCode` in HKLM 64/32-bit or HKCU; always off Windows; none here 2026-11-22) -> `privacy:cc-managed`.
- Any `"type": "http"` hook, even when equal to main: in a candidate's settings -> `privacy:http-hook:<file>`; in the launch root's -> `privacy:http-hook:.claude/<file>` (instance `*`).

**Current login:** `current_verified` = passes checks 1, 2 and 4. Picked when verified, not limited, and used under the threshold or unknown; else overflow. `current_reason`: `current-ok` / `current-unknown` when picked, else current's first failing reason (`no-home`, `no-home:ambiguous`, `no-home:envelope`, `no-home:duplicate`, `unreadable:.claude.json`, `identity-mismatch`, `money:extra-usage`, `limited`, `limits:malformed`, `near-limit`). A built-in current with `CLAUDE_CONFIG_DIR` in the picker's env (any value, even `~/.claude`) is outside the envelope: `current_verified: false`, `current_reason: no-home:envelope`, `current_extra_usage: unknown`, and `privacy:process-env` refuses all. A Team current keeps these rules.

**Overflow:** rotation order, minus current, restricted by `--only`, minus logins failing a check or at/over the threshold. Lowest known used wins; ties -> rotation order; none known -> the first unknown. Reason `overflow`; none left -> exit 3, `none-usable`.

**Known limits** (accepted, JC 2026-11-22):
1. The current-login Agent seat runs under the lead session's own machine, org and hook settings: a global privacy refusal blocks overflow only, not the current seat.
2. A slot's credentials file is trusted to match its `.claude.json` account.
3. Hooks identical to the main login's, and plugin hooks, are trusted as JC's own baseline.
4. The child fetches and silently applies org settings at start (non-interactive); the cache check cannot close that window, and an mtime proves only that something wrote the file.
5. The usage snapshot can be up to 30 min old and a build can cross 90% mid-run: the monthly cap is the bound, not zero.

**Output:** `--json`: `instance` (id or null), `reason`, `used` (pct or null), `current_verified`, `current_extra_usage` (`off` / `on` / `unknown`), `current_reason`, `refused` [{`instance`, `reason`}]; plain: the first six as `key=value` (null: `none` / `unknown`). Exit 0 picked, 3 none usable, 2 bad input or internal error (one fixed line naming the flag, file or exception class, never a value). No exit 1.

## Antigravity decision and its sources

JC 2026-11-22 chose "Reviews + builds, everywhere", told Google may train on consumer-plan chats, citing Theo (T3's maker), https://x.com/theo/status/2124264935505199294, 2026-11-21: "T3 Code has officially supported Antigravity with their provided integration for months now. There is zero risk to using Gemini subs in T3 Code." That is the integrator's statement, not Google's: Google's FAQ still says wrapping `agy` in third-party agents is unsupported on consumer plans, and consumer Interactions may be used for training (report 2026-11-17). JC accepted both, for client repos too.

## Antigravity models, round check and screenshots, with their probes

- **Models** (`orchestrator_capabilities` 2026-11-22; the T3 route's first live call, the Carbon build probe, PASSED 2026-11-24 - see "Antigravity builder" below): `gemini-4-neon` (thought_level low|medium|high|xhigh, default medium), `gemini-4-carbon` (low|medium|high|xhigh per orchestrator_capabilities 2026-11-24, default high; never send xhigh to Carbon; on the Pro plan), `gemini-4-hydrogen` (low..xhigh), `gemini-pro-orchestrator-neon` ("Orchestrator (Neon)": Neon plans and repairs the plan, Hydrogen executes; thought_level low|medium|high, listed 2026-11-28). `gemini-4-argon` and `gemini-3.8-flash` are removed by Google on 2026-11-30 (antigravity.google/docs/models): never route to them after that date. The instance's Claude Opus / Sonnet 5.5 are never used (Claude work stays on the Claude logins).

- **Round check first (JC 2026-11-23, narrowing JC's 2026-11-22 every-round choice):** Reviewer AG, the "Paid Reviewer G in T3" cases below and their default skip log apply to round 1 of a real build only; a later round runs only Reviewer G as stand-in (case 3; pro-consult.md, "Reviewer G as stand-in"), never AG. Any other re-review round launches no Neon seat, writes no skip record and waits for none; the pending live AG re-review test is void, because Neon no longer reviews re-reviews.

- **Screenshots for UI reviews (JC 2026-11-26):** when a round reviews a user-facing surface, the lead renders the changed screens to PNG (surfaces.md, renders; fixture or test data only, never a client's live data) and lists their absolute paths in Reviewer AG's `task`, asking it to open each one and report clipped text, overflow and misalignment beside its code findings. Probe 2026-11-26: Neon on Antigravity opened a PNG with `read_file` and found all three planted defects (clipped text 7 px over the edge, a box overflowing its row, an off-centre label). When AG is skipped, or outside T3: `gemini-api analyze -m gemini-4-neon -i <png> "<scope>"` (own and test pages only; its guard refuses client content). The review record adds `shots=<n>`; after 10 such UI reviews, the lead compares real/leads against UI reviews without screenshots and tells JC (observational, not a controlled test).

## Antigravity builder, with its benches

- **Antigravity builder:** `gemini-pro-orchestrator-neon` (thought_level high; JC 2026-11-28 after a 3-task bench against Carbon high - byte-exact rename, multi-file feature, real-codebase feature: same pass/fail on every check, about 1.5x faster on all 3, ~/.fabstra/x-post/argon-bench/BENCH-LOG.md rounds 4-5; both still edited a pinned existing test and dropped an old caller's saved data, so the spec rule below stays; `gemini-4-argon` is never used after 2026-11-30; spare `gemini-4-carbon` high, then `gemini-4-neon` high, on a quota, limit or model-removed/not-found error) builds (a) any task JC names ("antigravity builds T2", "use antigravity for T<n>"), and (b) by default, contract- and mechanical-tier tasks in a T3 session (JC 2026-11-23: use the Pro plan before buying Ultra), and in the picker's no-Claude order (above). Hard-tier tasks stay on `model-router:builder` unless JC names them, and so does a contract or mechanical task on the critical path (a later wave waits on it). A hard-tier task JC names for Antigravity runs on `gemini-4-neon` (thought_level high), not the Orchestrator, whose Hydrogen executor is the routine-work pairing (JC 2026-11-29, after Google's Antigravity guidance: Neon executor for complex tasks, Hydrogen for routine); its spare is `gemini-4-carbon` high on a quota, limit or model-removed/not-found error. On every Antigravity builder model limited, a default-routed task goes to `model-router:builder` at the tier's effort, logged `seat=antigravity-builder fallback=claude`; in the no-Claude order it follows that order's next step instead. Every Antigravity builder spec (the Argon bench below and the 2026-11-28 Orchestrator/Carbon rounds are the reason) names every existing caller and stored-data format the change must keep working, and says in so many words that existing tests are never edited - a clash with one is reported, not fixed (bench 2026-11-23, 26 Argon runs: review recall 8/8 like Neon at half the time; builds pass hidden tests, but on conflict or unstated compatibility Argon changed the guard - an old caller's data, an existing test - in 4 of 4 runs). Argon runs 3-6x slower than Claude.

  - A task with a user-facing surface (JC 2026-11-28): the spec also names `~/.claude/skills/design-pass/references/gemini-frontend-design.md`, written out as an absolute path, as the craft guide to read first - Google's frontend skill tuned for Gemini 4 (demolab, Apache-2.0, vendored verbatim). The design-pass block, the project's own design system and brand rules win wherever they differ from it.

- **Pools** (JC 2026-11-24: there is no separate Argon weekly pool any more): one shared Gemini pool (5-hour and weekly) for every Gemini 4 model, and a Claude & GPT pool FabStra never uses. Builds and Reviewer AG draw on the same pool: when the T3 usage panel shows the weekly bar at 80% or more, default-routed builds go to `model-router:builder` so reviews keep their quota. A quota error on one seat's model switches it to its spare, logged `antigravity pool switch <from> -> <to>`.

- **Supersedes, for T3 sessions only,** the "Parked" status and the agyseat rule that a fresh Fable always reviews the Antigravity builder. The agy CLI wrapper (`scripts/agyseat.py`) stays parked as pro-consult.md says.

## Privacy facts

- Facts (2026-11-22): T3 delegate children run non-interactive, so org-pushed (server-managed) settings apply there with no approval dialog and no cache write (code.claude.com/docs/en/server-managed-settings.md). Team-plan admins see usage metrics only, not prompts (code.claude.com/docs/en/analytics.md); Enterprise orgs can read Claude Code transcripts through the Compliance API (platform.claude.com/docs/en/manage-claude/compliance-sessions).

- T3 managed policy is a presence rule (T3 server bundle, 2026-11-20): all refused `privacy:t3-policy` when the policy file exists with any content (Windows `C:\Program Files\T3Code\policy.json`, macOS `/Library/Application Support/T3Code/policy.json`, Linux `/etc/t3code/policy.json`), the Windows key `HKLM\SOFTWARE\Policies\T3Tools\T3Code` exists, or the running server's `managedPolicy` (`--t3-runtime`) is not `null`; a source that cannot be determined, or a missing or invalid runtime file, also refuses. No policy on this PC (2026-11-22).

- The gate reads cached settings at pick time; the child fetches its own at start, so a setting pushed in between is not seen.

## What T3 does not change

- Excluded categories (SKILL.md); the pairing rule (phases.md).
- The hop rules and the "Reviewer fallback" table (transport.md).
- The credits pool rules outside T3 (transport.md).
- Lane B (lane-b.md), apart from its Astra build route above. Lane D retired JC 2026-12-03 (references/archive/2026-12-03-lane-d.md).
- The logbook rules (phases.md, "The run logbook").
