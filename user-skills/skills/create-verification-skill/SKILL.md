---
name: create-verification-skill
description: "Create and dry-run a project `verify` skill that proves work like a real user (localhost UI, real API/CLI runs, anti-facade checks, DONE WHEN proof). Use after a non-trivial build lacking one."
---

# Create Verification Skill (Poteto / Real-User Verify)

Build a lean, copy-pasteable project verification skill so any agent **proves its changes like a real user** instead of trusting unit tests or mocks. Complements `harden` (property/invariant tests) and inherits global `AGENTS.md` / `CLAUDE.md` rules (`browser-harness`, Windows no-popup, no-commit).

## Target Path
- Primary: `<repo>/.claude/skills/verify/SKILL.md` (picked up automatically by Claude Code >= 2.1.351 built-in `/verify`; mirror/symlink to `<repo>/.agents/skills/verify/` if the repo uses `.agents/skills/`). Inside a FabStra run, follow `~/model-router/skills/fabstra/references/verify-skill.md` for its strict 3-Role Feature-Map shape.
- Optional CI/cloud companion: `<repo>/scripts/check.sh` (fast `<2 min` unified check runnable from a fresh clone on Ubuntu/CI without real secrets) + `.claude/hooks/on-stop.sh` (gated to `CLAUDE_CODE_REMOTE=true` for cloud sessions).
- Never create project verify skills globally under `C:\Users\<you>` unless the target is a workspace-wide tool.

## Non-Negotiable Rules
1. **Copy local safety boundaries:** Read `AGENTS.md` / `CLAUDE.md` from `<repo>` up to the client root and copy every hard boundary (no live prod writes/sends, blocked hosts, frozen pins) into the top `Safety Boundaries` section.
2. **Real artifact, zero facades (Tobi bar):** Exercise the live running app/binary/handler — never stop at `tsc`, lint, or mocked unit tests. Verify real state/data changes and wired handlers (plus `0` console/network errors and rendered PNGs read via `read_file` on Web/UI surfaces). For flaky/stateful flows, investigate and fix the root cause of any failure before restarting a **3 consecutive clean runs** sequence (never retry-until-green).
3. **Browser & cleanup hygiene:** Web/UI uses `browser-harness` (`new_tab` / `own_tab`, JC's Chrome, `BH_PROJECT_DIR=<client-root>`) or T3 `preview_*` in preview flows — never Puppeteer, and Playwright only if the repo already has an established Playwright CI suite that JC explicitly runs. Stop temp servers (or reuse running port), delete temp fixtures, and leave `git status` unchanged from pre-verify (no leftover temp files; never stash, reset, or commit existing work; `windowsHide: true` / `CREATE_NO_WINDOW`, never `detached: true` on `win32`).
4. **Shift Left on late catches (`~/.agents/skills/shift-left/SKILL.md`):** Whenever live verification or JC catches a repeatable defect late, push the guard as far left as possible — if a faster type, lint, or unit/property test can catch it in milliseconds before starting the app, add that first; if it requires the live app/UI/DB, lock it into `verify/SKILL.md`'s Golden User Checks (with a deliberate break-test) so it never escapes twice (auto on own repos for in-scope code/tests; 1-tap ask on clients/configs).

## Workflow

### 1. Inspect Repo (Read-Only)
Use `fastsh` in `<repo>` to inspect entrypoints (`package.json`, `pyproject.toml`, `Cargo.toml`, `Makefile`, `docker-compose*`, `.env.example`), existing checks (`tests/`, `__tests__/`, `.github/workflows/`, `.harden/`), and living docs (`AGENTS.md`, `CLAUDE.md`, `REVIEW.md`, `spec.md` — anchor checks to `spec.md` when present). Classify surfaces: **Web/UI**, **API/Worker/Webhook**, and/or **CLI/Library**.

### 2. Pick & Vet 2–5 Golden User Journeys ("3 AM List")
- **Pause to vet the journey list first:** After Step 1, draft the candidate critical user journeys — asking *"what would wake you up at 3 AM?"* and including **failure paths** (declined payment, auth/expired token, upstream error, empty state), not just happy paths — and **pause for JC to confirm/trim the list** before building the full E2E suite.
- **Hardest journey first + multi-point checkpoints + break-test:** Build the most complex full-stack journey first (solving auth, per-test seeded data, and test-mode/stubbed external APIs in one template). Assert **2+ checkpoints** per journey (both UI/response confirmation AND persisted DB/history state so agents cannot hardcode responses). Use **accessible role/label locators** and **explicit state waits** (no brittle CSS selectors or fixed `sleep()` waits). Right after a new E2E check first passes, **deliberately break the feature once** to confirm the test actually turns red before restoring it.
- **Web/UI:** Start localhost dev/preview → open via `browser-harness` (`own_tab`) → assert `0` console/page/network errors → run 2–3 real actions (load, filter/submit/navigate, empty/error state) → capture PNG and inspect via `read_file` (desktop + mobile if responsive). For interactive UIs, games, or stateful flows, include a **deterministic self-play / scenario command** that runs dozens of journeys in seconds (and optional clip verification via `gpt-6.3-astra` for heavy motion/audio).
- **API/Worker & Real Local DB:** Keep external client APIs (GHL, Xero, Close, Slack, n8n, Make) strictly offline/stubbed (or vendor test mode where safe), **but** for repos with SQL or migrations (Postgres/Prisma/Alembic/Supabase), run DB integration checks against a **real local Postgres/Supabase container** with per-test seeded data instead of a mocked DB. Hit health + 2–3 core routes/events (including 1 auth/validation failure + 1 idempotency/retry path) → verify status codes, schema, and real side effects.
- **CLI/Library:** Build/install → run real commands on temp fixtures → verify exit codes, stdout/stderr, and output files.
- **Perf / Resource Guard:** If a frozen `speed-pass` / `maxout` benchmark exists, add a fast smoke check asserting latency, CPU, RAM, storage, or bandwidth stays within the locked budget.

### 3. Write `<repo>/.claude/skills/verify/SKILL.md` (<100 lines, pointer-based)

```markdown
---
name: verify
description: End-to-end real-user verification for <repo>. Run after any non-trivial change before claiming done.
---

# Verify <repo>

## Safety Boundaries
- <copied from project AGENTS.md / CLAUDE.md: offline/local only, no live prod writes>

## Prerequisites & Startup
- <exact build/start command, localhost URL/port, health check>

## Golden User Checks (run in order)
1. **<Journey 1>:** <exact command / browser-harness steps> → **Pass:** <observable number/state>
2. **<Journey 2>:** ...
3. **Self-play / Perf Guard (if applicable):** <scenario harness or locked budget smoke check>

## Evidence & Anti-Facade Bar
- Report observed stdout/exit code (plus `0` console/network errors and rendered PNG path read via `read_file` for Web/UI surfaces). For stateful/flaky flows, diagnose and fix any failure before restarting 3 consecutive clean runs.
- **Shift Left on misses:** Any repeatable defect caught here shifts left into the fastest layer that catches it (type/lint/unit test first, or a new break-tested Golden User Check here).

## DONE WHEN
- `<single copy-pasteable command that prints exit=0 + hard numbers (latency/count/errors=0)>`

## Cleanup
- <stop temp server, delete temp fixtures, confirm no leftover temp edits vs pre-verify (never stash/reset/commit uncommitted work)>
```

### 4. Mandatory Dry-Run & Cloud/Stop-Hook Gotchas
Never hand over an untested skill: run the generated `verify/SKILL.md` end-to-end right now, fix any broken path/port/command, and report the exact skill path, covered journeys, dry-run pass/fail verdict, and observed `DONE WHEN` output.

When adding a Claude Code `Stop` hook (`.claude/hooks/on-stop.sh`) + `scripts/check.sh` for long-running or cloud sessions:
- Exit `2` on check failure (never `1` — Claude Code treats exit `1` as a broken hook and lets Claude stop!).
- Send failing output to stderr AND print a non-empty stdout fallback (`echo "Checks failed"`) before `exit 2` (if stdout is empty and stderr says `"no such file"`, Claude Code mistakes it for a missing hook script).
- Cap retries at 3 via `/tmp/check.tries` (so impossible failures stop cleanly) and gate with `[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0` so local un-sandboxed hooks don't run untrusted code outside a sandbox.
- Protect `.claude/hooks/**`, `.claude/settings*.json`, `scripts/check.sh`, and `tests/acceptance/**` with `Edit(...)` deny rules in `.claude/settings.json` (and `.github/CODEOWNERS` on team repos), and verify `on-stop.sh` exits `0` on green and `2` on a purposely broken test in a fresh temp clone.
