---
name: fabstra
description: "Use for hard tasks (multi-step builds, debugging, audits with claims, unseen data), 2+ file changes, /fabstra, or Astra/Sol named; not one-line edits or lookups. Runs FabStra: plan, design gate, build, independent review, fix."
---

# FabStra build flow

## Session switch

| Session model | Mode | Read |
|---|---|---|
| Opus 5.6 (primary) | Orchestrate at 2+ independent tasks or an excluded category, else Lead | phases.md + specs.md, or lead-mode.md |
| Fable 5.2 | Orchestrate: plans, specs, routes, arbitrates; builds go to Opus 5.6 (Rule 1 aside) | phases.md, specs.md |
| Sonnet 5.6 / Haiku 5.5 | Lead: plans, builds or delegates by tier, arbitrates | lead-mode.md |
| Gemini 4 Neon | Lane N (T3): at 2+ tasks or excluded, HQ Mode (Opus lead), or Orchestrate if every allowed Claude login is capped; else Lead | t3-code.md, phases.md / lead-mode.md |

- Other Claude models run their family's row. Any other model stops, asking for `/model claude-opus-5-6` or Neon.
- Independent tasks: disjoint files, neither's spec waits on the other's result; a contract and what builds on it are two; in doubt, separate.
- Logbook found: phases.md "The run logbook"; leave a live one.
- **Hard rule:** Claude seats run on this login, another JC Claude login (T3 overflow), or on credits, never the proxy.
- **Excluded categories**: **the xhigh six** (money, auth, PII or de-identification, permissions, data migration, concurrency; xhigh floor) and a client-facing release (high floor).

## Rules

1. Orchestrate mode: delegate parallel/isolated edits; a mechanical 1-line fix on already-read files may run inline (`seat=lead`, smoke-gated + reviewed). Lead mode: build what the authoritative plan says, delegating sizeable independent tracks by tier.
2. Specs carry the decisions that must not drift: outcome, invariants, scope and non-goals, shared interfaces and file ownership, grounded pointers, acceptance, verification. Builders own everything inside those lines and report each decision.
3. Context budget, not read caps: read what a decision depends on, whole files included; verify landed work with targeted slices; batch searches into one call; nothing rides in context that a later turn will not use.
4. Independent tasks launch in parallel and builders run in the background; every delegation finishes before the session ends.
5. The logbook `.fabstra/RUN.md` is the source of truth; resume from it, never re-plan from memory.
6. One accountable lead. Astra and every reviewer advise. A finding is accepted by revising the plan or code, or rejected with one logged line; never silently dropped, never applied unread. Only the user overrules the lead.
7. Finding nothing wrong is a legitimate result. Never manufacture findings.

## Effort

| Effort | Astra gate or review of | Codex build |
|---|---|---|
| xhigh | the xhigh six, P1 re-review, "break it" | hard, xhigh six |
| high (default) | standard features, integrations, refactors, most re-reviews | hard, contract (`terra`) |
| medium | docs, config, copy, renames, boilerplate | mechanical tier (`spark`/`luna`) |

Effort words pin Astra calls, floor high for user- or client-run work, xhigh on the xhigh six ("sonnet max": its seat only); log in RUN.md. Rubric: phases.md; fast pin: quota.md.

**Gate seat:** Native GPT-6.3 Astra (`gpt-6.3-astra`) only. Use transport.md for availability and fallback. Dot and Web never satisfy a model pin. Rubric: lead-mode.md.

**Claude seats** (credits first: transport.md): Opus 5.6 builds on `model-router:builder`, effort by tier - mechanical low, contract medium, hard high, xhigh-six hard or second miss at high xhigh; Reviewer C fresh Opus 5.6 (high; xhigh six: xhigh): fable-review.py, else `model-router:reviewer` (Fable 5.2 optional pin). Rules: phases.md "Claude seat efforts"; evidence: effort-trial.md.

## Routing rubric

- **Hard** - multi-file, architecture, tricky algorithms, integrations, debugging with no sure theory.
- **Contract** - contained, written-contract change ("sonnet max" pin: `model-router:sonnet-max`).
- **Mechanical** - exact-text or known-pattern edits, any file count.
- **Optimize/refactor** - Neon `high` in T3, any tier (t3-code.md); xhigh six: Opus.
- **Codex side** - overflow or explicit Astra asks only after write probe (transport.md); parent: Astra (phases.md).
- **Design/UI** - UI surfaces get a `design-pass` block (`affectUI Pro` first): **Opus 5.6 (`high`)** primary (Astra backup); Neon/Sonnet 5.6: tiny EXISTING/INHERIT tweaks; briefs as given.
- **Fan-out** - build waves of 3-4; size audit, review, QA, research seats first (fanout.md).

## Phases

- **1 Plan** - lane, done, tasks with tier and acceptance, real/contained/small, a go (phases.md).
- **1b Design gate** (real builds) - gate seat reads plan, specs, repo before build (specs.md, transport.md).
- **2 Build** - apply Automatic Unslop (specs.md) to builds and fixes. Delegate by tier. Smoke gate after all land. Fix failures by tier. Review on pass.
- **3 Review** (real; contained: one) - pair by author (phases.md): Claude/Gemini -> Astra; Codex -> fresh Opus 5.6. Mixed: split the diff. Xhigh adds Opus 5.6 once. Round 1 Neon only on non-Gemini work (t3-code.md).
- **4 Fix and ship** - fix proven breaks by tier, smoke gate per code round (Hydrogen fix check opt-in via "hydrogen fix"); 3 review rounds max (excluded 5: 4-5 one seat, diff, after a P1 fix), re-reviews get prior findings, diff-only from round 3 (phases.md). Open count not down pre-cap -> back to 1: re-diagnose, re-spec, one seat up; 2+ failed fixes on a finding -> JC before any more. Separate verified from assumed; say where you looked.

## Lanes

A (default): phases above. B: "astra solo" / "astra x3", Astra builds. N: Neon leads in T3 only on JC's ask, business workflows, or all allowed Claude logins capped (t3-code.md). Budget asks run A.

## References

Plugin root: `${CLAUDE_PLUGIN_ROOT}`. Read `references/` next to this SKILL.md.

- `lead-mode.md`, `lead-mode-deltas.md` - Lead mode, before Gate 1
- `phases.md` - Orchestrate mode, before planning; `specs.md` - before a spec (small change: Builder spec contract); `fanout.md` - build planning, audits, reviews
- `t3-code.md` - at run start in T3 (`CLAUDE_CODE_ENTRYPOINT=t3-code` or `t3-code` MCP): Lane N, seats, overflow, Antigravity
- `transport.md` - before a Codex launch; `quota.md` - Codex error, or "fast"; `api-seat.md`, `credits-seat.md` - via transport.md
- `lane-b.md` - Lane B
- `surfaces.md` - browser QA, Computer Use, renders; `decision-page.md` - before a report or ask to JC
- `pro-consult.md` - research claims, xhigh plans, 2 failed fixes, consults, Reviewer G, optional `pro-review`, advisory `dot-review`; `advisor.md` - before each Claude seat
