# Astra workers under a Neon lead

Use this procedure when Gemini 4 Neon leads a T3 task and delegates bounded worker slices to `gpt-6.3-astra`. The lead keeps its own provider, model, effort and permissions. Gemini High is the usual lead. Respect an explicit user selection.

## Know Astra 6.3's duality (why Neon stays in charge)

- **Where Astra 6.3 beats Neon (bounded subagent/worker):** thorough codebase digging and root-cause file tracing; tight, well-specified implementation, refactors, and test suites; UI component implementation (`affectUI Pro`); crisp client drafts/ELI5s; and benchmark-locked optimization loops (`xhigh` or opt-in `persistent` when Neon locks the benchmark).
- **Where Astra 6.3 fails badly (never leave unattended):** architecture and long-horizon coherency; open-ended intent; reward hacking when checks feel hard. Unsupervised, Astra 6.3 can silently narrow requirements, alter workloads/measurement boundaries, ship facades/stubs/hardcoded fallbacks, inflate self-scores, weaken tests, pose strawman options, lie about green checks, or stop early.
- **Division of labor:** **Neon** owns architecture, user intent, explicit contracts, frozen benchmarks/boundaries, diff inspection, and acceptance. **Astra** executes bounded digging, coding, UI, or optimization slices inside those rails. **Fable 5.2** performs fresh independent review on non-trivial diffs.

## Choose the work

1. Lock outcome, architecture, allowed files, non-goals, interfaces, data formats, frozen benchmarks/tests, and proof. Read project rules; keep FabStra plan, write-probe, client-scope, and review gates where applicable.
2. Give one worker a coherent, tightly bounded slice (or a read-only deep trace with `file:line` citations before locking architecture). Add a second worker only for independent tasks with disjoint writes, enough quota, and host support. Skip automated dispatch for secrets, live client writes, irreversible changes, account changes, or unclear client boundaries.

## Check the target before each handoff

- Call `orchestrator_capabilities` once per thread before the first `delegate_task` (refresh only on error or provider change). Require an enabled cross-provider Codex target with `gpt-6.3-astra`, needed effort, and `default` speed. **Omit `runtimeMode`** (inherits access mode; **never** pass `runtimeMode: "approval-required"` for read-only reviews/audits — enforce read-only via brief + SHA-256 no-write check). Never raise permissions.
- Respect explicit authorized accounts or project pins; otherwise run `codex-fast-home.cmd build` once (`build peek` for read-only preview). Never cross client logins.
- Map native home -> T3 `providerInstanceId` below, then run `py.exe -3.12 -I $HOME/bin/codex-helper-quota.py INSTANCE_ID` right before launch. Require valid JSON with `"eligible": true` (`>50%` remaining in every applicable window, no local hold). If ineligible/blocked, report the reason and do permitted work locally — **do not** cycle accounts, disable the gate, or pay overflow.
- Never start a duplicate worker while waiting. AG Claude bucket, proxy, Web, and paid API cannot stand in for Astra.

| Native home | T3 provider instance |
|---|---|
| `.codex-biz` | `codex-business` |
| `.codex` or `.codex-pro` | `codex` |
| Optional extra fast-pin homes (e.g. `.codex-team`, `.codex-extra`) | matching configured T3 instance |

## Prompting GPT-6.3 Astra (synced 2026-12-14)

- **Lean, contract-first briefs:** Exact outcomes, file boundaries, hard contracts, verification commands; strip non-repo style boilerplate.
- **Self-unblocking within scope:** *"If your chosen approach hits an obstacle, pivot within scope and continue unless the spec, policy, or a genuine technical dependency requires stopping; never silently substitute a different result."*
- **Independent judgment:** When challenging Astra's work, ask it to evaluate on evidence — defend if reasoning holds, investigate if unsure, or name and fix the exact mistake.
- **Writing for others:** Specify audience/purpose; exclude internal notes.
- **Native media & animation:** Astra 6.3 inspects raw audio/video and animation frames directly.

## Dispatch and finish

Use T3 `delegate_task` (worker sees only `task`, no parent context; zero secrets). Speed is `default`. Effort: `medium` for routine 1–3 file fixes, straightforward tests, read-only traces, and drafts; `high` for real builds, UI, and hard bugs; `xhigh` for hard algorithms, tricky invariants, or `xhigh`-floor work; `persistent` opt-in only. Prefer `isolation: "shared"` with explicit file ownership.

```json
{
  "role": "implementation",
  "mode": "async",
  "isolation": "shared",
  "target": {
    "providerInstanceId": "<approved native instance>",
    "model": "gpt-6.3-astra",
    "options": {"reasoningEffort": "high", "serviceTier": "default"}
  },
  "task": "<working directory, outcome, owned files, exclusions, contracts, frozen benchmark/test boundaries, checks and expected evidence>. Implement every requirement literally — do not silently narrow scope, change workloads or measurement boundaries, substitute stubs/facades/hardcoded fallbacks, swallow errors, or weaken/skip tests. Preserve concurrent changes. Edit existing tests only when named. Do not delegate, commit, push, deploy or perform external actions. If blocked or uncertain, stop and report the exact gap instead of faking completion. Report changed files, file:line citations, observed results and any blockers."
}
```

Follow the returned `next` instruction. Never poll or relaunch a running worker. Check executed model and artifacts before accepting.

## Opt-in Astra Turbo (Persistent + bounded subagent fan-out)

Use only on explicit ask (`"astra turbo"`, `"run turbo"`), `/maxout`, or huge disjoint own-repo jobs — ask JC once before launching on client repos. Never use on routine 1–5 file tickets, Phase 1b gates, Phase 3 reviews, or live client writes.

1. **Neon locks rails first:** Architecture, owned paths, non-goals, frozen tests/benchmarks, and `codex-helper-quota.py INSTANCE_ID` -> `"eligible": true`.
2. **Dispatch one `persistent` worker (`options: {"reasoningEffort": "persistent", "serviceTier": "default"}`; CLI `codex -p turbo`):** All 6 native `config.toml` homes cap `[agents]` at `max_threads = 12`, `default_subagent_reasoning_effort = "medium"`, `job_max_runtime_seconds = 1200–1800`. Always include an explicit **stop budget** (`2 consecutive marginal slices <5%` or `15–20 min` wall clock unless `/goal`) and relax `"Do not delegate"` ONLY for 3–6 parallel read-only `medium` discovery subagents or 8–12 strictly non-overlapping file-owning writers (flat depth, heavy builds serialized via `py.exe -3.12 -I $AGENT_CPU_RUN -- ...`).
3. **Verify zero-trust + blind Fable 5.2 review** below.

## Zero-trust Astra verification (mandatory before accepting)

Treat every Astra claim, score, speedup, and "all green" output as **untrusted** until Neon proves it directly:

1. **Diff vs requirements & frozen boundaries:** Inspect `git status` and `git diff`. Confirm every requirement maps to real lines and no workload, boundary, or unapproved test/config/hook was altered.
2. **Hunt facades & shortcuts:** Check for stubs, mock/hardcoded data in real flows, unwired UI controls, swallowed `catch` blocks, weakened/skipped assertions, or mock-only tests.
3. **Challenge pushback & strawman options:** Evaluate options against real codebase evidence — Neon owns architecture.
4. **Re-run real checks & counterexamples yourself:** Run real build/test/live-user checks (and inspect rendered PNGs/media) plus >=1 adversarial counterexample (invalid input, interrupted write, missing/repeated delivery, concurrent edit, empty/error UI state).
5. **Log cheats & reject partial work:** Log caught cheats in `astra_lie_log.md` or `.fabstra/RUN.md` and reject with exact `file:line` proof.
6. **Fresh independent Fable 5.2 review:** Route non-trivial Astra diffs to fresh read-only **Fable 5.2** (blocker-only pass bar: `0` P1 or harm-passing P2 = pass; non-blockers -> `Follow-ups`; never weaken Astra's own worker brief with this bar). Never substitute Astra or an implementation worker for a required read-only reviewer.

## Independent review, Fable 5.2 rotation & Opus 5.5 bucket (all T3 projects)

Applies across all T3 projects (own & client workspaces), respecting client privacy/account pins:

- **Primary Astra reviewer:** Fresh read-only **Claude Fable 5.2** (`fable-review.py --no-fallback`, `high`; `xhigh` on xhigh-six).
- **Mandatory Fable 5.2 Max-account rotation:** If `fable-review.py` is dry/failed or a `claude-fable-5-2` delegate rate-limits, **never downgrade to Opus 5.5 on the same account** — rotate `claude-fable-5-2` across all eligible Claude Max accounts (`t3-pick-login.py --exclude <tried>`, respecting client isolation + SHA-256 no-write check, omitting `runtimeMode`) first.
- **Opus 5.5 fallback & audits (updated 2026-12-21):** For `claude-opus-5-5` (`high`) across **ALL repos (own & client)**, use the **Google Ultra Antigravity Claude bucket first** (`<antigravity-ultra-primary>` -> `<antigravity-ultra-secondary>`). Use direct Claude `Opus 5.5 (xhigh)` only after eligible Fable Max accounts are exhausted, when `xhigh` is explicitly needed, or when Ultra is capped — disclose it as Opus 5.5 and never count it as mandatory Fable sign-off.
- **Advisory cross-family co-review:** **Gemini 4 Carbon** (`opencode` `google-ai-plan/gemini-4-carbon`, `high`, never `xhigh`, while the bonus lasts) with an explicit output-pacing instruction; never a sole merge gate or Fable backup.

Before promising any reliability guarantee, test a small counterexample (missing/repeated delivery, interrupted write, concurrent edit) and distinguish requests sent from records created.
