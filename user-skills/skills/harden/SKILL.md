---
name: harden
description: Turn fixed bugs into property/invariant regression tests, hunt implicit invariants with runnable counterexamples, produce a read-only dead-code prune report, or lock a repo's golden user paths with registry + drift lock + anti-bypass CI (`lock`). Auto-use after non-trivial bug fixes (bug-tests) and before shipping high-risk changes touching auth, webhooks, retries, syncs, billing, or external writes (invariants). On-demand for repo-wide sweeps, prune reports, or golden-path locks. Latency/speed stays in speed-pass.
---

# Harden

Four proof-first quality passes adapted from Poteto's, Alex Lavaee's, and KingBootoshi's high-leverage engineering workflows for client repos and automations. Speed/latency stays in `speed-pass`.

**Hard rules (always hold):**
1. **Read client rules first:** before touching or auditing any sub-project, read every `AGENTS.md` in parent folders above it (stopping before `C:\Users\<you>`).
2. **Offline only:** never hit live client APIs, databases, webhooks, Slack, Make, n8n, GHL, Close, Xero, or Monday. Stub external I/O locally.
3. **No unapproved packages:** use `hypothesis` (Python) or `fast-check` (TS/JS) only if already installed in the repo; otherwise write a zero-dependency deterministic seeded generator using the repo's native test runner (`pytest`, `vitest`, `node --test`, `jest`).
4. **No silent deletes or commits:** `prune` is strictly read-only until JC approves a slice. Never commit, push, or modify tracked client files during a read-only sweep.
5. **Clean temp files:** place temporary worktrees or repro scripts inside the client's established scratch/worktree directory (never directly under `C:\Users\<you>`), and clean them up when finished unless asked to keep them.

## Modes

| Mode | When it runs | Goal | Proof gate |
|---|---|---|---|
| `bug-tests` | **Auto** after any non-trivial bug fix; **on-demand** for git-history sweeps | Turn a fixed bug (or past `fix:` commits / `AGENTS.md` incidents) into a property/invariant test covering the whole bug class | **Time-travel check:** test fails on the pre-fix code (or mutated target) and passes on HEAD |
| `invariants` | **Auto** before shipping risky diffs (auth, webhooks, retries, syncs, billing, external writes, stateful flows); **on-demand** for repo sweeps | Extract implicit invariants + impatient-user / TLA+ event-ordering rules from code + `AGENTS.md` and either break them with a runnable counterexample or cite the enforcing guard | Every reported bug has a **runnable offline repro** (or TLA+ counterexample trace ported to a test) that fails on HEAD (`file:line` + command + observed output) |
| `prune` | **On-demand only** (never auto-run) | Find dead files, unused exports/helpers, duplicate scripts, and stale code | Caller proof (grep + dynamic/route/cron/script check) + risk tier; **report only, delete nothing** |
| `lock` | **On-demand only** (`harden lock`) | Lock a repo's golden user paths (registry, one owner, tiered state-machine spec + negative control, drift lock, anti-bypass CI) | Phase A read-only gap audit first; Phase B incremental PRs where a broken golden path fails CI by itself and unrelated edits stay fast |
| `sweep` | **On-demand** (`harden sweep`) | Run `bug-tests` (top 3–5 historical bug classes) + `invariants` (top 5–8 invariants) read-only and report findings | All findings verified by running real code |

## Boundary with FabStra & sibling skills (zero overlap)

- **Inside a FabStra run:** never run `harden invariants` as a second standalone pass after Phase 3. Instead, builders fold `harden bug-tests` into their bug-fix test step (seeded property test + pre-fix failure proof), and Phase 3 / Neon G reviewers apply `harden invariants`'s runnable offline counterexample rule.
- **Outside FabStra** (solo edits, Codex/Antigravity runs, or contained fixes that skip FabStra): auto-run `bug-tests` after non-trivial bug fixes and `invariants` before shipping risky diffs.
- **Sibling skills:** latency stays in `speed-pass`; single-diff downstream checks stay in `blast-radius`; n8n prod log triage stays in `triage` (hands off to FabStra → `harden bug-tests` locks the bug class); runtime shell safety stays in `careful`; machine audits stay in `audit-kit`.

For detailed per-mode recipes, invariant checklists, and zero-dependency property test templates, read `references/modes.md` alongside this file.

## Execution flow

1. **Scope & stack (1 minute):** identify repo root, parent `AGENTS.md`, language/test runner, and whether `hypothesis` or `fast-check` is already installed. Never install new dependencies.
2. **Run the selected mode(s):**
   - **`bug-tests`:** pick the bug just fixed (or top 3–5 real bug commits/gotchas in a sweep). State the *general bug class* (not just one input), write a property/fuzz test over generated inputs (boundaries, empty/null, duplicates, retries, malformed strings/enums, ordering), and prove it catches the pre-fix bug while passing on HEAD.
   - **`invariants`:** list the 5–8 highest-stakes implicit invariants for the diff or repo (auth/JWT, idempotency/double-sends, destructive writes/deletes, silent exit-0/fallback failures, allowlists/routing targets, wire boundaries, and **impatient-user / TLA+ event-ordering** on stateful flows: double-clicks, mid-flight restarts, interrupted saves, out-of-order callbacks/retries). Try to **falsify** each one with a small offline script (or interleaving/TLA+ model check) importing the real code. Classify every invariant strictly as:
     - `COUNTEREXAMPLE` — runnable offline script reproduced the violation on HEAD (paste command + exact failure).
     - `PROVEN` — cited `file:line` guard/test makes the bad case unreachable.
     - `UNPROVEN` — depends on live/external config not readable offline (state what is missing; never report as a confirmed bug).
   - **`prune`:** map entrypoints (routes, CLI scripts, webhooks, cron/Make/n8n callers, `package.json` scripts, tests), then list unreferenced files/exports/duplicates with exact line counts and risk tier (`SAFE`, `VERIFY-EXTERNALS`, `KEEP`). Stop after the report.
   - **`lock`:** run **Phase A (read-only audit)** first: list golden user paths (`entry -> state -> owner files -> existing tests -> gaps`), duplicate truth owners, architectural boundary leaks (circular imports, private internal imports), always-on dead-code check gaps, and existing bypasses (`.skip`, `@ts-ignore`, `eslint-disable`), then stop for JC's go. On go, land **Phase B** incrementally: Golden Path Registry + changed-file test map, tiered state-machine spec + broken-config negative control + drift lock, boundary fuzz + 1 E2E per path, architectural boundary lint + fast CI dead-code check (e.g., `knip` / `vulture` / `ruff` / compiler unused flags), guardrail-path protection (flag or block unapproved edits to CI, lint configs, `AGENTS.md`, `REVIEW.md`), short ADRs + anti-bypass CI (allowlisting pre-existing vendor/optional-DB skips, blocking *new* bypasses), and a lean pointer in `AGENTS.md` without clobbering existing client rules.
3. **Verify before reporting:** run every generated test and counterexample script yourself. Drop any finding that doesn't actually reproduce or cannot be grounded in real `file:line` evidence.
4. **Report format:** keep the summary tight:
   - **Confirmed counterexamples** (severity, `file:line`, invariant broken, exact repro command + observed failure).
   - **Property tests verified** (bug class, time-travel/mutation proof: FAIL on pre-fix -> PASS on HEAD).
   - **Cleared invariants** (short table with `PROVEN` / `UNPROVEN` + `file:line`).
   - **Prune candidates** (only in `prune` mode; total lines recoverable, grouped by risk tier).
