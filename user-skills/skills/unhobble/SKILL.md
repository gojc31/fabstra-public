---
name: unhobble
description: "Audit Claude Code and Gemini harnesses (prompts, permissions, Auto Mode, skills, hooks, REVIEW.md) against Anthropic's Dec 2026 playbooks. Reports and stages diffs; applies only on approval."
---

# Unhobble — Dual-Harness Prompt, Environment & Verification Auditor

Use this skill when auditing or tuning `CLAUDE.md`, `AGENTS.md`, `settings*.json`,
`REVIEW.md`, skills, sub-agent definitions, custom agent loops (`fable-review.py`,
`bridge.py`, MCP tools), or hooks for modern frontier models. It pairs Anthropic's
Dec 8, 2026 *Unhobbling agent harnesses*, Dec 16, 2026 *Rethinking Claude Code best
practices* (environment, Auto Mode, deny rules, Stop hooks, CI, and cloud sessions), and
Dec 21–22, 2026 **Claude Opus 5.6 / Sonnet 5.6 prompting & migration guides** with
cross-harness drift and Gemini 4 transferability checks.

## When to use which audit

| Surface | Primary command | Notes |
|---|---|---|
| `CLAUDE.md`, Claude skills, rules | `/doctor prompt-audit` (Claude Code >= 2.1.339) | Built-in Claude Code prompt check; `/context` checks startup token tax |
| Auto Mode & legacy `permissions.allow` | `/permissions`, `/auto-mode-setup`, `claude auto-mode critique` | Prune old `allow` rules that bypass Auto Mode; guard `git push` via `permissions.ask`, or a written push rule in `autoMode.allow` plus force-push asks |
| Live app verification & PR review | `/verify`, `/code-review`, `/ship`, `/steward` | Built-in Claude Code >= 2.1.351 workflows; pair with `REVIEW.md` (5-nit cap) |
| Custom Claude API prompts / tool schemas | `/claude-api prompt-audit` (bundled with Claude Code; the marketplace plugin copy is stale) | Checks Group 1–4 prompt anti-patterns |
| Custom Claude API harness code | `/claude-api harness-audit` | Checks Group H1–H4 + elapsed time + `report_problem` |
| Full dual-harness & Dec 16 environment audit | `python scripts/unhobble_audit.py <roots...> --format md` | Deterministic settings, permissions, hook & drift scanner (`H1`–`H4`, `X1`, `E1`–`E9`); stdlib only. It does not judge prompt wording: you do (Workflow step 2) |

## Dec 16, 2026 Environment Enforcement Rules (`E1`–`E9`)

| Rule | What it catches | Action |
|---|---|---|
| `E1-ALLOW-BYPASSES-AUTOMODE` | Legacy `permissions.allow` rules (`gh pr *`, `git push *`, `git add *`, `python -c`, broad `Read(~/**)` / `Read(//c/Users/...)`) that bypass Auto Mode | Prune stale allow rules via `/permissions` or set `autoMode.classifyAllShell: true` |
| `E2-AUTOMODE-UNCONFIGURED-PUSH` | `defaultMode: "auto"` with no `autoMode` block or no `permissions.ask`/`deny` guard on `git push` (Auto Mode defaults allow pushing to default branch). The script cannot judge rules written in plain English, so it still reports this when the user has their own push rule | Read `autoMode.allow` yourself. The user's own push rule there settles it: drop the finding once every force-push form (`--force`, `--force-with-lease`, `-f`, `+branch`) is on `ask`/`deny` or excluded by that rule. Then never suggest putting plain `git push` back on `ask`. No such rule: run `/auto-mode-setup` (keep `"$defaults"`) and add `Bash(git push *)` + `PowerShell(git push *)` to user `permissions.ask` |
| `E3-MISSING-IRREVERSIBLE-DENY` | Missing home secret `Read`/`Edit` deny rules (`~/.ssh/**`, `~/.aws/**`, `~/.cli-proxy-api/**`), destructive git/merge denies, or repo `Edit` denies protecting hooks/settings/`scripts/check.sh`/`tests/acceptance/**` | Add deterministic `permissions.deny` rules (native Windows has no local Claude sandbox; keep `Read`/`Edit`/`Bash`/`PowerShell` denies tight). For `gh pr merge`, a PR merge rule the user wrote in `autoMode.allow` settles it the same way once `gh pr merge --admin` is on `ask`/`deny` in both shells |
| `E4-STOP-HOOK-EXIT-BUG` | `.claude/hooks/*stop*.sh` missing `exit 2` (exit `1` lets Claude stop!), missing stdout fallback (`echo "Checks failed"`), or missing 3-try cap | Exit `2` with stderr diagnostics + stdout fallback + `/tmp/check.tries` 3-try cap; gate local runs with `CLAUDE_CODE_REMOTE=true` |
| `E5-INLINE-NODE-CHILD-PROCESS-HOOK` | Inline `node -e` hooks calling `child_process` in `settings*.json` | Move logic to a `.mjs` file invoked directly (`node <file>`) to avoid Defender `SuspExec.SE` and Windows terminal popups |
| `E6-REVIEW-MD-NO-NIT-CAP` | `REVIEW.md` missing a nit cap (risks 50-round auto-fix nit loops) or file:line evidence rule | Add `"Style and naming are a Nit. Report five of those at most."` and `"A claim about behavior needs a file and a line as evidence."` |
| `E7-STARTUP-TOKEN-TAX` | `CLAUDE.md` / `AGENTS.md` > 12,000 chars (~3k tokens loaded every turn), including codebase tours, lint rules, or deploy runbooks | Move enforceable rules to deny rules / hooks / CI and move tours/runbooks to on-demand skills; keep 1 plain sentence for Auto Mode and cloud Project threads (which ignore repo `settings.json`) |
| `E8-PERMISSION-BYPASS-FLAG` | `defaultMode: "bypassPermissions"`, `sandbox.allowUnsandboxedCommands: true` (sandbox fallbacks), or `--dangerously-skip-permissions` / `--yolo` / approve-everything flags in scripts or runner configs (`dontAsk` is the locked-down auto-deny mode and is never flagged) | Remove blanket bypass flags and sandbox fallbacks; use scoped `Auto Mode` + deterministic `permissions.deny` / `ask` rules |
| `E9-UNATTENDED-PROPAGATION-GAP` | Unattended runners or repo `Stop`-hook configs that drop standing constraints at compaction or fail to propagate guardrails/denies to sub-agents and cloud runs | Re-inject standing constraints via `PreCompact` / `.fabstra/RUN.md` recovery, pass explicit guardrails in sub-agent briefs, and mirror cloud-critical limits in `CLAUDE.md` + CI |

## Core Unhobbling Principles (Dual-Harness, updated 2026-12-22 for Claude 5.6)

| Anti-pattern | Claude 5.6 (Opus 5.6 / Sonnet 5.6) & 5.x | Gemini 4 (Neon / Helium) | Action |
|---|---|---|---|
| **Verification rituals** ("double-check your work") | +~23% cost, 0% accuracy gain; Opus 5.6 self-verifies natively | Same — inflates redundant reads | Replace with concrete acceptance criteria & deterministic tests |
| **Over-broad or unbounded scope / subagents** | Can read more than a research task needs; already writes shorter than 5.5, so old "be brief, drop grammar" rules hurt | Same — watch runaway fan-out | State exact owned files, non-goals, and a subagent cap; delete dated brevity rules |
| **Over-allocating `max` effort on coding** | FrontierCode 2.0 (Anthropic, 2026-12-21): Opus 5.6 `medium` 56% vs `xhigh` 57.6% ($3.12/task); Sonnet 5.6 `medium` 47% ($0.59). Official starting point for both is `medium` | Keep Neon `high` default | Calibrate `effort`: `medium` routine, `high` default, `xhigh` hard coding, `max` deep research only |
| **Legacy thinking / schema assumptions (5.6 API)** | Thinking is **always on** (`thinking: disabled` errors); thinking summaries no longer stream; structured outputs can stop with `stop_reason: "schema_enforcement_failed"` (discard and resend); compaction needs `max_tokens >= 16k` (64k at `xhigh`/`max`) | N/A | Use `output_config.effort`, preserve unmodified thinking blocks in tool loops, validate JSON downstream |
| **Redundant intermediate reviewers** | +~89% cost on per-step review | Same — keep 1 plan gate (real/excluded) + 1 final check | Dedupe stacked plan/pre-done consults; measure marginal `unique=` hits |
| **Reasoning scaffolds** (`<brainstorm>`, "step by step") | **High risk:** can trigger `reasoning_extraction` refusal | N/A (Neon uses native thinking level) | Strip from all Claude-bound prompts; scope CoT bans cleanly |
| **Standing delegation mandates** ("never write even 1-line fix") | +~55% cost, cold-start overhead | Quota choice, not capability limit | Delegate for parallelism or isolated context; allow inline 1-line fixes |
| **Unscoped boosters** (`MUST`, `CRITICAL`, "be extra careful") | +~11% cost & over-corrections; use `effort` param + positive "why" rules instead | Stronger literal over-eagerness | Keep caps only on Keep-List safety/money/approval rules |
| **Hidden or undersized budgets** | Early wrap-up or unexplained `PARTIAL` | Same; watch compaction-vs-warn threshold mismatch | State real `$` / turn / minute limits cache-safely; align warn < compact |
| **No sense of time** | Opus 5.6 / 5.5 pace sub-agents strongly to elapsed time | Same for `/swarm` and unattended runners | Append `[clock: elapsed <s>s / <limit>s]` to tool results (cache-safe) |
| **No broken-env report channel** | Unattended runs burn timeout or end `ERROR` silently | Same (`claude-bridge`, headless workers) | Add `report_problem` tool or `scripts/report-problem.py` -> `~/.fabstra/harness-reports.jsonl` |
| **Cross-harness drift** | Stale `.bak`/`.proposed`, contradictory rules | `${CLAUDE_PLUGIN_ROOT}` unset; YAML `hooks:` ignored in Antigravity | Single source of truth (symlinks); use Antigravity `hooks.json` for real guards |
| **Prose that talks instead of enforcing** | Startup token tax & apologized workarounds | Same — unread rules dilute real constraints | Sort prose: delete (repeats code) / convert to test or lint & delete / keep short (human call); measure startup token tax |

## Keep-List (Never Flag for Removal)

Never recommend removing:
1. Named human approval gates, as the user's current rules set them (for example: delete, overwrite, force-push, send, publish, payment, live client write). The standing go for commit, push, PR and merge is also a decision: don't flag it as a missing gate.
2. Security, secret-redaction, PII/client-isolation, and spend-cap backstops (`--max-usd`, `safety-net`, `client-guard`, `read-scanner`, `gemini-data-guard`).
3. Deterministic completion verification (running actual tests, linters, typechecks, smoke gates, acceptance criteria).
4. Independent final review rules on excluded categories (money, auth, PII, permissions, migration, concurrency) and loop bounds (review-round caps, nit caps, retry limits) so audits never strip them as style clamps.
5. Explicit finishing-work rules that name legitimate stop conditions.

## Workflow

1. **Scan first (read-only):**
   ```powershell
   python <skill-dir>/scripts/unhobble_audit.py <target-paths> --format md --out audit-report.md
   ```
   Pass `--json` for CI/eval integration.
2. **Judge the wording yourself:** Read each file in scope and flag instructions that waste effort or hurt results on the target model. Judge meaning in context. Never flag lines that ban or quote a bad pattern, or anything on the Keep-List. Use the principles table above for what to look for, and cite `file:line`.
3. **Audit what talks instead of enforcing:** Inspect apologetic comments (`for now`, patches, excuses), rules, skills, and startup text read before the first message. Sort each sentence into **delete** (repeats code), **convert to lint/test then delete**, or **keep short** (human call). Group comment apologies by root cause; count total startup token tax and list text files never opened.
4. **Verify & settle by blind experiment:** Read cited lines and confirm provenance (`git blame` or dated decision tags) before cutting. Every prompt/harness change is a hypothesis: lock the prune rule *before* scoring, then run **Full / Short / Near-Empty** (3x each, graded blind) or before/after A/B evals (cost, turns, latency, escaped bugs, `unique=` hit rate); cut whatever loses.
5. **Apply one change at a time** after explicit user approval, and re-run the repo's existing test suite untouched.
