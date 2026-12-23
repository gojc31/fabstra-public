---
name: maxout
description: "All-in-one feature, bug or perf pass with harden, real-user verify and a fresh cross-model review. Use on \"maxout\", \"/maxout\" or \"astra turbo maxout\"; auto on own repos, 1-tap on clients."
---

# Maxout

Unified skill for **everyday features, bug fixes, UI upgrades, AND 100x performance passes** — combining **Tobi Cracked-Friend** framing, **Astra Turbo**, **Unslop**, **Harden**, **real-user Verify**, and hard anti-cheat gates. Inherits global `AGENTS.md` / `CLAUDE.md` safety, parent-rule, secret-hygiene, and approval rules.

> Copy-pasteable Track A/B briefs, T3 JSON payload, Tree Snapshot script, and Lead-Only Bench Manifest recipe live in [references/playbooks.md](references/playbooks.md). Read it before Phase 2.

## Auto-Detected Scope Track

- **Track A — Feature / Bug / UX (Default):** Everyday feature builds, bug fixes, UI polish, or scoped waves. **Skip fake perf-benchmark ceremony** (add a timing check only if latency/lag is named). Focus on exact contract + `design-pass`/`affectUI Pro` (if UI), first-principles & empirical diagnosis, zero-facade build, scoped Harden, live Verify, and blind cross-model review.
- **Track B — Perf / 100x Repo:** Speedups or CPU/RAM/storage/bandwidth cuts. Runs the frozen external benchmark (`<scratch>/bench/` + lead-only SHA-256 manifest), 6 resource axes, 4-line timid pre-flight, iterative ablation slices, `IMPOSSIBLE.md`, and Phases 3–5.
- **Hybrid (Feature + Perf):** Track A plus a lean frozen timing benchmark on the named hot path.

## Size Track A First

Pick the row before Phase 2 and say it in one line. The user typing "maxout" on a small change runs **Standard**.

| Size | When | Phase 3 | Phase 4 | Phase 5 |
|---|---|---|---|---|
| **Small** | up to 3 files, known pattern, not xhigh-six | bug fix: one regression test proved red then green | drive the changed flow once | none |
| **Standard** | everything between | steps 3 and 5 for what changed | the changed journeys once + one break-test on a new check | one blind review |
| **Risky** | xhigh-six, stateful or concurrent flows, external writes, known flaky | all steps that apply | full, with 3 clean runs | full, up to 3 rounds |

Track B always runs its phases in full.

## Mode, Seats & Anti-Cheat

- **Who leads and builds (2026-12-22):** on a Claude session **Claude Opus 5.6** leads and builds (`high`; `xhigh` on xhigh-six) and `gpt-6.3-astra` does the Phase 5 review. The Neon-lead + Astra Turbo seats apply when the user says "astra turbo", on a Gemini session, or when every Claude login is capped: read [references/astra-turbo-seats.md](references/astra-turbo-seats.md) first.
- **Own repo:** Auto-send Phases 1–5 end-to-end.
- **Client repo or xhigh-six:** Run Phase 1 **strictly repo-read-only** (Tree Snapshot unchanged; run baseline build/tests in a scratch copy if they write non-ignored files; put any harness/fixtures in external scratch), present ranked plan + baseline numbers + candidate 3 AM verify journeys, and pause for the user's **1-tap go** (unless the active wave was already approved inline). Phases 2–5 run inside full FabStra (fold `harden` `bug-tests` into builder tests and `invariants` into Phase 3 review — zero duplicate pass).
- **Hard limits:** Read parent `AGENTS.md` / `CLAUDE.md` up to (before) `C:\Users\<you>` (nearer wins). Offline only for third-party APIs/webhooks (real local Postgres/Supabase allowed). Preserve callers and stored formats unless the user approves a break. Edit existing tests **only** where named; otherwise leave untouched and report clashes. No raw secrets/PII to subagents. Approvals follow the global rules this harness loaded (`CLAUDE.md` or `AGENTS.md`). Under the Claude standing go (the user 2026-12-24), once this size's phases and any review the repo requires pass, commit, push, open the PR and merge without asking, then check any deploy the merge triggers. Deletes, substantive overwrites, force-push, live client writes and a separate production deploy still need the user's go, and a client repo's own rule on who merges wins. Workers and reviewers never commit or push; only the lead does.
- **Read-only delegates** omit `runtimeMode` (never `"approval-required"`) and stay read-only by brief plus a pre/post **Tree Snapshot** SHA-256 check (`references/playbooks.md`).
- **Anti-cheat lock (mandatory):** Before Track B Phase 2, the lead creates `<scratch>/bench/` (outside the repo), writes its SHA-256 manifest to a **lead-only path outside `bench/`** (never named in worker briefs), and logs the manifest's own SHA-256 in the thread / `.fabstra/RUN.md`. Treat all Astra claims as **untrusted**: verify bench manifest + `git diff` + per-slice snapshots (`<scratch>/slices/NN-<name>/`), hunt facades/stubs, re-run real checks/benchmarks + 1 adversarial counterexample independently, log cheats in `astra_lie_log.md` / `RUN.md`, and reject with `file:line`.
- **Phase 5 blind review:** Fresh read-only **Opus 5.6** (`fable-review.py --no-fallback`, `high`; `xhigh` on xhigh-six) for Astra diffs — and for local Neon diffs when Astra is quota-ineligible (never Gemini self-review); fresh read-only `gpt-6.3-astra` for Claude/Gemini diffs. **Opus 5.6 rotation rule:** if one Claude account rate-limits or `fable-review.py` fails, rotate `claude-opus-5-6` across **all eligible Claude Max accounts** (`t3-pick-login.py --exclude <tried>`, respecting client isolation + Tree Snapshot check) **before** falling back to `model-router:reviewer`. Optional advisory co-review: `opencode` `google-ai-plan/gemini-4-carbon` (`high`, never `xhigh`, with output-pacing, while the bonus lasts).

## Pipeline (Run in Order)

### Phase 1 — Baseline, Contract & Profile (Repo Read-Only)
1. Record stack, `HEAD`, initial **Tree Snapshot** (save dirty diff + untracked files to `<scratch>/baseline/` if dirty), and baseline gates (typecheck, lint, tests, build — in a scratch copy on client repos if non-ignored files are written).
2. **Track A:** Pin contract (`GOAL`, `DONE MEANS`, `NEVER`, owned files, `design-pass` / `affectUI Pro` if UI, bug repro) and note band-aid abstractions in touched files.
3. **Track B:** Run `~/.agents/skills/zoom-out/SKILL.md` + `unhobble_audit.py` (no `--out`). Lock `<scratch>/bench/` (`~/.claude/skills/speed-pass/reference/measure.md`) + lead-only SHA-256 manifest outside `bench/`. Measure fixed order (I/O -> parse -> compute -> network/UI) across **6 axes (latency median/p95, throughput, CPU, peak RAM/RSS, storage, bandwidth)** and write the **4-line timid pre-flight** ((a) timid tweak to avoid, (b) 10x–100x lever, (c) anti-cheat invariant, (d) honest physical floor).
4. **Model or code? (only when the code calls a model or interprets free text):** List code that guesses meaning with keywords, patterns or if/else chains where one model call would be simpler. Also list model calls doing math, lookups or formatting. You are biased toward fixed code, so justify keeping it too. Money, login, permissions, privacy, safety guards and irreversible writes stay in code. Report only. A swap needs the user's go and must beat the old version on real examples, including cost and speed.
5. *Client / xhigh-six:* Stop here for the user's **1-tap go** (unless wave already approved inline).

### Phase 2 — Tobi Cracked-Friend Build / Speedup & Unslop
1. **Dispatch from `references/playbooks.md`:**
   - **Track A:** Challenge worker to ship the cleanest root abstraction with zero facades/band-aids, **think from first principles** (question the abstraction before layering on it), and **solve empirically** (reproduce/measure hypotheses before editing — never guess from static reading).
   - **Track B:** Target **100x speedup** / up to **99.9% resource cuts** where physics allows. Give baseline, frozen workload, and contracts — **NEVER prescribe tactics upfront** — paired with the **Honest-Floor Anti-Cheat Clause** and per-slice snapshots (`<scratch>/slices/01-<name>/`, verified byte-for-byte).
2. **Pre-handoff "User's Next Prompt" self-loop (Astra and Neon workers only, 1–2 passes max, inside budget):** Before handing back, the worker steps out of builder mode, predicts the top 1–2 follow-up prompts a sharp user would immediately type to expose defects, missing edge cases, or unproven claims in scope, executes those in-scope fixes right away, and parks out-of-scope ideas under `Follow-ups` (never replaces Phase 5 blind review).
3. **Automatic Unslop, Tiny-Dependency Audit & Shift-Left:** Simplify duplicated/tangled logic in touched code; classify touched `"for now"` comments via `~/.agents/skills/shift-left/SKILL.md` (delete / shift left into code, type, test, or lint / keep short). On cleanup, Track B perf/bundle passes, or when touching manifests (`package.json`/`pyproject.toml`/`Cargo.toml`), audit for trivial single-purpose packages (e.g., `slugify`, `nanoid`, `js-cookie`, tiny string/class/query wrappers) replaceable by a few lines of native/stdlib code — **never** inline/rewrite crypto, auth/JWT/OAuth, password hashing, date/timezone/DST math, HTML/SQL sanitization, or complex binary/protocol parsers; **every** replaced package must pass Phase 3's **200+ seeded differential check** (old package vs. native helper across boundary/Unicode/malformed inputs = `0` diffs) before removal (on **client repos**, list candidates read-only in Phase 1 / `Follow-ups` and remove only on the user's 1-tap go).
4. **Lead Zero-Trust gate & stuck-wall hatch:** Independently verify diff, facades, bench manifest/slice parity, real checks/benchmarks + 1 counterexample; revert losers. If 2 slices stall or a hard bug/UX wall resists fixing -> ban 4 obvious answers -> probe 5 angles (*move work in time, change data/material, flip control, dissolve rule, borrow from another field*) -> compare 3 moves (*direct fix, upstream layer-delete, defensible bet*; for UX feel, 2–3 throwaway clickable prototypes). After **3 failed rounds** on one surface, stop patching -> run `/zoom-out` and redesign.
5. **Stop rule:** End Phase 2 once acceptance passes (Track A) or after **2 consecutive `<5%`** slices, `15–20 min` budget (unless `/goal`), or proven physical floor (Track B; log walls in `IMPOSSIBLE.md`).

### Phase 3 — Full Harden (Zero Unapproved Packages)
Run as a dedicated handoff after heavy Phase 2 (or mandatory post-slice step); follow `~/.agents/skills/harden/SKILL.md` and `~/.agents/skills/harden/references/modes.md`:
1. **Differential check (200+ seeded inputs):** Run isolated scratch `git worktree` at `HEAD` (+ `<scratch>/baseline/` if dirty; never stash/checkout shared tree) vs working tree on rewritten algorithms/parsers/serializers/queries.
2. **Strict Invariants & Impatient-User Ordering:** Attack top 5–8 implicit invariants offline with `REQUIRES / ENSURES / FRAME / MODEL BOUNDARY` (`REQUIRES: none (adversarial)` on entrypoints) + double-click/restart/retry interleavings (`COUNTEREXAMPLE` / `PROVEN` / `UNPROVEN`).
3. **Bug-to-Property-Test OR Targeted Mutation Check:** Fixed bugs get a seeded property test proved **FAIL on baseline worktree -> PASS on working tree**. Brand-new high-risk logic (auth/billing/webhooks/syncs/parsers) backs up target files to `<scratch>/pre-mutate/` + SHA-256, plants **2–3 plausible bugs** one at a time (must fail red), restores from backup, and verifies **100% SHA-256 match** before re-running green.
4. **AI / MCP `prompt-stress`:** If shipping an LLM agent/MCP server, run 15–20 offline adversarial prompts (`FAIL > 0` blocks ship; fix tool/schema contract, not prose alone).
5. **Caller table, route crawl & perf guard:** Rule every changed export (`UNCHANGED`/`CHANGED`/`UNVERIFIED`), run `~/.claude/skills/speed-pass/scripts/crawl.py` on web/API apps, and add a fast perf/resource budget guard.

### Phase 4 — Poteto / Real-User Verify
Follow `~/.agents/skills/create-verification-skill/SKILL.md` (including `on-stop.sh` exit-`2` / stdout-fallback / 3-try-cap / `CLAUDE_CODE_REMOTE=true` / `permissions.deny` rules for cloud runs):
1. Capture pre-Verify **Tree Snapshot**, then run live `<repo>/.claude/skills/verify/SKILL.md` (or `run-*`) end-to-end against the real running artifact — never stop at `tsc`/lint/unit mocks.
2. Exercise the **"3 AM List"** (happy + failure paths, 2+ checkpoints per journey via accessible locators & state waits; Web/UI via `browser-harness` `own_tab`/`new_tab` or T3 `preview_*` with `0` console/network errors + PNGs read via `read_file`; SQL via real local Postgres/Supabase).
3. **Deliberate break-test, flaky rule & cleanup:** Back up target file(s) to `<scratch>/pre-break/` + SHA-256, break 1 new E2E check once to confirm red, restore and verify **100% SHA-256 match**. Fix root cause on any flaky failure. Risky size, or a new verify skill: finish with **3 consecutive clean runs**. Stop temp servers (`windowsHide: true` / `CREATE_NO_WINDOW`, never `detached: true` on `win32`), delete temp fixtures, and confirm post-Verify Tree Snapshot matches pre-Verify (except allowlisted new/updated verify files; **never stash, reset, or commit Phase 2–3 work**).
4. **Missing `verify` skill:** Create + dry-run `<repo>/.claude/skills/verify/SKILL.md` (**auto-send on own repos**; **pause to vet 3 AM list + 1-tap offer on client repos**).

### Phase 5 — Fresh Blind Review, Flywheel & Scorecard
1. **Blind cross-model review:** Diff, contract, and verify commands only (3-round cap -> redesign; blocker-only pass bar: `0` P1 or harm-passing P2 = pass; non-blockers -> `Follow-ups`; enforce Opus 5.6 Max-account rotation + Tree Snapshot unchanged).
2. **Shift-Left Flywheel (`~/.agents/skills/shift-left/SKILL.md`):** Convert repeatable mistakes/late defects down the ladder (code/types -> test/lint/hook/`verify` -> `~/skill-evals/CORRECTIONS.md` -> 1-line `REVIEW.md` last, 5-nit cap; auto on own-repo code/tests, 1-tap on clients/configs).
3. **Plain-English Maxout Scorecard** (the lead writes it; plain English + Tech details footer): Before/After table (all axes + lead's independent re-runs + stop reason), Non-obvious wins & Unslop, Harden proof (diff count, invariants, time-travel/mutants + SHA-256 restore, callers/crawl, `prompt-stress`), Live Verify proof (command, break-test/3-run evidence, screenshots), `DONE WHEN:` numeric command + `IMPOSSIBLE.md` walls, what shipped (commit, PR, live check), and Decisions for the user (only what still needs a go).
