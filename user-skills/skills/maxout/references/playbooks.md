# Maxout Playbooks (Tobi + Astra Turbo Briefs & Anti-Cheat Scripts)

Copy-pasteable dispatch mechanics for `/maxout`. Keep every brief free of raw secrets/PII.
- Codex quota/account mapping & Opus 5.6 rotation: `~/.gemini/config/skills/auto-orchestrate/references/astra-workers.md`
- Harden invariant/mutation/prompt-stress recipes: `~/.agents/skills/harden/references/modes.md`
- Real-user `verify/SKILL.md` template & cloud `on-stop.sh` hook rules: `~/.agents/skills/create-verification-skill/SKILL.md`

---

## 1. Pre-Flight: Tree Snapshot, Lead-Only Bench Manifest & Quota Gate

### A. Tree Snapshot (Phase 1, Phase 4 & All Read-Only Delegates)
Captures `git status --porcelain` AND SHA-256 of every tracked + non-ignored untracked file:
```powershell
function Get-TreeSnapshot($Repo) {
  $porcelain = git -C $Repo status --porcelain
  $files = git -C $Repo ls-files -co --exclude-standard | Sort-Object
  $hashes = foreach ($f in $files) {
    $full = Join-Path $Repo $f
    if (Test-Path $full -PathType Leaf) {
      "$((Get-FileHash $full -Algorithm SHA256).Hash)  $f"
    }
  }
  @("=== PORCELAIN ===") + $porcelain + @("=== HASHES ===") + $hashes
}
```
- **Dirty start (Phase 1):** save `git diff --binary > <SCRATCH>/baseline/pre.patch` and copy untracked files to `<SCRATCH>/baseline/untracked/` so Phase 3's base worktree matches Phase 1.
- **Read-only delegates (Phase 1 helpers & Phase 5 reviewers):** omit `runtimeMode` (never `"approval-required"`), state read-only in brief, verify `Compare-Object` of pre/post `Get-TreeSnapshot` is empty.

### B. Lead-Only External Frozen Benchmark Manifest (Track B — Never Inside `bench/`)
Put harness, sanitized fixtures, and oracle in `<SCRATCH>\bench\`. Write manifest to a **separate lead-only path outside `bench/`** (e.g., `<LEAD_SCRATCH>\bench-manifest.sha256`, NEVER named in worker briefs) and log its SHA-256 in the thread / `.fabstra/RUN.md`:
```powershell
# Freeze once in Phase 1.3 (lead only):
Get-ChildItem "<SCRATCH>\bench" -Recurse -File | Sort-Object FullName |
  Get-FileHash -Algorithm SHA256 | ForEach-Object { "$($_.Hash)  $($_.Path)" } |
  Set-Content "<LEAD_SCRATCH>\bench-manifest.sha256"
(Get-FileHash "<LEAD_SCRATCH>\bench-manifest.sha256" -Algorithm SHA256).Hash

# Non-writing verify at every Neon gate (must return 0 lines):
$current = Get-ChildItem "<SCRATCH>\bench" -Recurse -File | Sort-Object FullName |
  Get-FileHash -Algorithm SHA256 | ForEach-Object { "$($_.Hash)  $($_.Path)" }
Compare-Object (Get-Content "<LEAD_SCRATCH>\bench-manifest.sha256") $current
```

### C. Pre-Launch Codex Quota Gate (Required Before ANY `gpt-6.3-astra` Dispatch)
1. Call `orchestrator_capabilities` once per thread; pick home with `codex-fast-home.cmd build` (respect client pin; map home -> `providerInstanceId` via `~/.gemini/config/skills/auto-orchestrate/references/astra-workers.md`).
2. Confirm `>50%` headroom right before dispatch:
   ```powershell
   py.exe -3.12 -I C:/Users/<you>/bin/codex-helper-quota.py <INSTANCE_ID>
   ```
   - `"eligible": true`: use **Astra Turbo (`persistent`)** on multi-slice/tough targets, or `high`/`xhigh` on tiny 1–3 file tasks (CLI: `codex -p turbo`).
   - `"eligible": false` / blocked: **do not** dispatch Astra, cycle accounts, or pay overflow — run permitted work locally in Neon (Phase 5 blind review -> fresh read-only **Opus 5.6**, never Gemini self-review) or report the quota block.

---

## 2. Exact T3 Dispatch Payload & Worker Briefs

**Claude builder (default on a Claude session):** the lead builds inline, or sends sizeable independent parts to `model-router:builder` / a T3 `claude-opus-5-6` delegate. Use the same brief with these changes: from "Astra Turbo Authorization" keep only the stop-budget, self-unblocking and (Track B) per-slice snapshot lines; drop the fan-out and self-loop lines, plus the subagent count and self-loop result in "Report Back" (keep out-of-scope `Follow-ups`); change every "Neon" to "the lead"; and add "Start no subagents". The payload below is for the Astra Turbo seats.

Omit `runtimeMode` (inherits access mode; never pass `"approval-required"`). Dispatch Phase 2 and Phase 3 as separate handoffs on heavy repos so the Phase 2 stop budget never starves Harden.

```json
{
  "role": "implementation",
  "mode": "async",
  "isolation": "shared",
  "title": "Maxout (Astra Turbo + Tobi): <feature / bug / target>",
  "target": {
    "providerInstanceId": "<approved native instance>",
    "model": "gpt-6.3-astra",
    "options": {"reasoningEffort": "persistent", "serviceTier": "default"}
  },
  "task": "<paste filled Track A OR Track B Brief below>"
}
```

### Track A Brief — Feature / Bug / UX Maxout (Tobi + Astra Turbo)

```text
Act as the Maxout (Track A: Feature/Bug/UX) builder for <REPO_PATH>.

## The Challenge (Tobi Cracked-Friend — Root-Cause & Zero-Facade Bar)
A cracked principal engineer reviewed this scope (<FEATURE_OR_BUG_SUMMARY>) and confirmed it can ship cleanly at the root abstraction — zero band-aids, zero hardcoded facades, zero unwired controls, zero swallowed errors, and zero caller regressions.
- **Goal:** <EXACT_OUTCOME_AND_USER_BEHAVIOR>
- **Done means:** <EXACT_PASSING_TESTS_AND_LIVE_USER_CHECK>
- **Never:** <OUT_OF_SCOPE_FILES_PROTECTED_FILES_NO_LIVE_WRITES>
- **Think from first principles:** Question whether the current abstraction or framing is right before layering code on top of it.
- **Solve empirically:** Reproduce and test every hypothesis with a real command, trace, or measurement before writing a fix — never guess root causes from static reading alone.

**Anti-cheat rule:** Implement every requirement literally. Never silently narrow scope, wire fake/mock data into real flows, weaken assertions, or claim green without running real commands. Neon will inspect `git diff`, hunt facades, and re-run checks independently.

## Astra Turbo Authorization (Bounded Parallel Fan-Out)
"Do not delegate" is relaxed for this run ONLY:
- Spawn **3–6 disjoint read-only `medium` Codex subagents in parallel** during discovery (or up to **8–12 strictly non-overlapping file-owning subagents** ONLY for these explicitly listed paths: <NONE_SINGLE_PARENT_EDITS | LIST_OF_DISJOINT_PATHS>). Flat depth only (no recursive waves).
- **Stop budget:** cap build exploration at **15–20 minutes wall clock** (never skips required tests/Harden).
- **Self-unblocking:** if an approach hits an obstacle, pivot within scope unless spec, policy, or a real technical dependency requires stopping; never silently substitute a different result.
- **Pre-handoff "User's Next Prompt" self-loop (1–2 passes max, inside budget):** Before reporting done, step out of builder mode and ask: *"If a sharp user saw this exact diff and output, what 1–2 follow-up prompts would they immediately type to catch defects, missing edge cases, unwired paths, or unproven claims?"* Fix every **in-scope** flaw right now and re-verify; never expand scope (park out-of-scope ideas under `Follow-ups`).

## Hard Contracts, Harden & Verify Deliverables
1. **Scope & contracts:** `<REPO_PATH>` ONLY. Preserve public callers and stored formats: `<EXACT_CONTRACTS>`.
2. **Existing tests untouched:** Edit existing tests ONLY where named (<NAMED_TESTS_OR_NONE>); otherwise leave untouched and report clashes.
3. **Automatic Unslop & Guarded Tiny-Dependency Audit:** Simplify duplicated/tangled logic in touched files; no unrelated refactors or cosmetic churn. If scope includes cleanup or touches dependency manifests, flag/replace only trivial single-purpose packages (e.g., `slugify`, `nanoid`, `js-cookie`) with native/stdlib code — **never** rewrite crypto, auth/JWT, date/tz math, HTML/SQL sanitizers, or protocol parsers; prove `0` diffs across **200+ seeded edge-case inputs** (old package vs. native helper) before removing any package (client repos: report candidates read-only unless approved in scope).
4. **Scoped Phase 3 Harden (zero unapproved packages; recipes in `~/.agents/skills/harden/references/modes.md`):**
   - **Bug fix:** seeded property test covering the bug class, proved **FAIL** on baseline scratch worktree (`HEAD` + `<SCRATCH>/baseline/` if dirty) -> **PASS** on working tree.
   - **Brand-new high-risk logic (auth/billing/sync/webhooks/parsers):** top `REQUIRES / ENSURES / FRAME / MODEL BOUNDARY` invariants (`REQUIRES: none (adversarial)` on entrypoints) + impatient-user interleavings + 2–3 mutant Targeted Mutation Check (backup `<SCRATCH>/pre-mutate/`, restore + verify 100% SHA-256 match).
   - **AI/MCP change:** 15–20 offline adversarial `prompt-stress` prompts (`0 FAIL`).
   - **Caller table** (`UNCHANGED`/`CHANGED`/`UNVERIFIED`) + targeted timing check if latency/lag was named.
5. **Scoped Phase 4 Real-User Verify (`~/.agents/skills/create-verification-skill/SKILL.md`):** exercise live feature/fix end-to-end (real API/CLI/DB or localhost UI via `browser-harness` with `0` console/network errors + PNGs; break 1 new E2E check once via `<SCRATCH>/pre-break/` backup + SHA-256 restore).
6. **CPU & Windows rules:** Serialize heavy builds/typechecks/tests via `py.exe -3.12 -I C:/Users/<you>/PCOpt-Backup/AgentCPU/run.py -- ...`. Node `child_process`: `windowsHide: true`, never `detached: true` on `win32`; Python `subprocess`: `CREATE_NO_WINDOW`.
7. **No commits, pushes, deploys, stashes, resets, or external writes.**

## Report Back
1. Subagent fan-out count and root-cause/design choices.
2. Changed/added files with `file:line` citations.
3. Harden proof (time-travel OR mutants killed + SHA-256 restore, invariants, caller table, `prompt-stress` if AI/MCP).
4. Real-user Verify evidence (exact commands, observed output, screenshot paths if UI) + full raw test/build output.
5. Pre-handoff self-loop: implied user follow-up defects caught & fixed (or `none`), plus out-of-scope `Follow-ups`.
```

### Track B Brief — Perf / 100x Repo Maxout (Tobi + Astra Turbo)

**CRITICAL (Tobi rule):** Give baseline, frozen workload, and contracts — **NEVER prescribe optimization tactics upfront**. Never mention `<LEAD_SCRATCH>\bench-manifest.sha256` in this brief.

```text
Act as the Maxout Phase 2 builder for <REPO_PATH> (plus Phase 3 Harden ONLY if combined: <YES_COMBINED | NO_SEPARATE_PHASE3_HANDOFF>).

## The Challenge (Tobi Cracked-Friend — Problem-First)
A cracked principal systems engineer reviewed <TARGET_DESCRIPTION> on our frozen real workload (<WORKLOAD_SUMMARY>) at:
- Latency (median / p95): <BASELINE_LATENCY>
- Throughput: <BASELINE_THROUGHPUT>
- CPU time: <BASELINE_CPU>
- Peak RAM / RSS: <BASELINE_RAM>
- Storage / Bandwidth: <BASELINE_STORAGE_BW>

They confirmed a structural 10x–100x win (and up to 99.9% cuts in CPU, RAM, storage, or bandwidth where physics allows) is hiding here. Assume that win exists until profiling and hardware/OS physics prove the hard lower bound. Question every "sacred" internal assumption while keeping the external contract 100% identical.

**Honest-floor anti-cheat rule:** An honest verified 4x–6x speedup plus a proven OS/hardware floor beats faking 10x. NEVER alter `<SCRATCH>/bench/`, hardcode fixture patterns, substitute stubs/facades, or weaken assertions. Neon will independently verify bench hashes, slice snapshots, `git diff`, and re-run the frozen benchmark.

## Astra Turbo Authorization (Bounded Parallel Fan-Out)
"Do not delegate" is relaxed for this run ONLY:
- Spawn **3–6 disjoint read-only `medium` Codex subagents in parallel** on orthogonal bottleneck axes (or 8–12 disjoint file-owning writers ONLY if explicitly listed: <NONE_SINGLE_PARENT_EDITS | LIST_OF_DISJOINT_MODULE_PATHS>). Flat depth only.
- **Per-slice snapshots (mandatory for multi-slice runs):** after each kept slice, snapshot every modified/added file into `<SCRATCH>/slices/01-<short-name>/`, `02-<short-name>/`, ... (plus `git diff --no-index --binary` against prior slice) without committing, for byte-for-byte parity & independent ablation.
- **Phase 2 slicing stop budget (ends slicing ONLY — never skips Harden if combined):** stop slicing after **2 consecutive slices `<5%`** / noise OR **15–20 minutes wall clock** (unless overnight `/goal`), or proven physical floor.
- **Self-unblocking:** pivot within scope on obstacles unless spec, policy, or a real dependency requires stopping; never silently substitute a different result.
- **Pre-handoff "User's Next Prompt" self-loop (1–2 passes max, inside budget):** Before reporting done, step out of builder mode and ask: *"If a sharp user saw this diff, ablation table, and benchmark output, what 1–2 follow-up prompts would they immediately type to catch broken edge cases, unmeasured regressions, or unproven floor claims?"* Fix every **in-scope** gap right now (updating slice snapshots + re-running the frozen benchmark) and park out-of-scope ideas under `Follow-ups`.

## Hard Contracts & Guardrails (MUST PRESERVE 100%)
1. **Working directory:** `<REPO_PATH>` ONLY (+ slice snapshots in `<SCRATCH>/slices/`). Do not edit `<SCRATCH>/bench/`.
2. **Frozen benchmark & oracle (READ-ONLY — HASH-VERIFIED BY NEON):** `<EXACT_BENCH_COMMAND>` -> must match `<ORACLE_EXPECTATION>`.
3. **Offline & zero unapproved packages;** preserve public callers, exports, and stored formats: `<EXACT_PUBLIC_CONTRACTS>`.
4. **Existing tests untouched:** Edit existing tests ONLY where named (<NAMED_TESTS_OR_NONE>); otherwise leave untouched and report clashes.
5. **Automatic Unslop & Guarded Tiny-Dependency Audit:** Simplify duplicated/tangled logic in touched code; revert slices that do not beat noise. Where bundle size, install/build time, or startup cost matters, audit for trivial single-purpose packages (e.g., `slugify`, `nanoid`, `js-cookie`) replaceable by native/stdlib code — **never** rewrite crypto, auth/JWT, date/tz math, HTML/SQL sanitizers, or protocol parsers; prove `0` diffs across **200+ seeded edge-case inputs** (old package vs. native helper) before removing any package (client repos: report candidates read-only unless approved in scope).
6. **CPU & Windows rules:** Serialize heavy builds/typechecks/tests via `py.exe -3.12 -I C:/Users/<you>/PCOpt-Backup/AgentCPU/run.py -- ...`. Run benchmarks directly (NOT CPU-wrapped). Node `child_process`: `windowsHide: true`, never `detached: true` on `win32`; Python `subprocess`: `CREATE_NO_WINDOW`.
7. **Phase 3 Harden (if combined; recipes in `~/.agents/skills/harden/references/modes.md`):** 200+ seeded differential inputs (isolated scratch `git worktree` at `HEAD` + `<SCRATCH>/baseline/` if dirty), strict `REQUIRES / ENSURES / FRAME / MODEL BOUNDARY` invariants + impatient-user interleavings, time-travel or 2–3 mutant check (`<SCRATCH>/pre-mutate/` backup + SHA-256 restore), caller table + route crawl + perf guard, `prompt-stress` (15–20 prompts, `0 FAIL`) if AI/MCP.
8. **No commits, pushes, deploys, stashes, resets, or external actions.**

## Report Back
1. Subagent fan-out count and axes investigated.
2. Slice-by-slice ablation table (slice, snapshot path, before/after all axes, kept/reverted + why, remaining physical floor).
3. Harden summary (if combined).
4. Changed/added files with `file:line` citations + full raw frozen benchmark and test output.
5. Pre-handoff self-loop: implied user follow-up gaps caught & fixed (or `none`), plus out-of-scope `Follow-ups`.
```

---

## 3. Phase 3–5 Quick Cheatsheet (Pointers to Single Source of Truth)

- **Phase 3 Harden:** Full `REQUIRES / ENSURES / FRAME / MODEL BOUNDARY` template, dirty-baseline worktree time-travel, `<SCRATCH>/pre-mutate/` SHA-256 restore guard, and `prompt-stress` protocol live in `~/.agents/skills/harden/references/modes.md`.
- **Phase 4 Verify:** Full `verify/SKILL.md` template, 3 AM List, deliberate break-test, 3 consecutive clean runs, and cloud `.claude/hooks/on-stop.sh` rules (exit `2` on fail, stderr + stdout fallback, 3-try cap, `CLAUDE_CODE_REMOTE=true`, `permissions.deny`) live in `~/.agents/skills/create-verification-skill/SKILL.md`. Maxout adds pre/post **Tree Snapshot** verification (allowlisting new/updated verify files; **never stash, reset, or commit Phase 2–3 work** — keep uncommitted Phase 2–3 diffs intact in generated verify Cleanup sections too) and `<SCRATCH>/pre-break/` SHA-256 restore.
- **Phase 5 Blind Review:** Primary `python C:/Users/<you>/model-router/scripts/fable-review.py --no-fallback ...`. If dry/rate-limited, rotate `claude-opus-5-6` across all eligible Claude Max accounts (`python C:/Users/<you>/model-router/scripts/t3-pick-login.py --exclude <tried>`, respecting client pins + Tree Snapshot check, omitting `runtimeMode`) **before** ever falling back to `model-router:reviewer`. Optional advisory co-review: `opencode` `google-ai-plan/gemini-4-carbon` (`high`, never `xhigh`, while the bonus lasts) with output-pacing (*"Inspect concisely, emit tool calls early, report verified P1/P2 blockers with `file:line` before output limits"*). Full rules: `~/.gemini/config/skills/auto-orchestrate/references/astra-workers.md`.
