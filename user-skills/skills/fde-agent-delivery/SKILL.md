---
name: fde-agent-delivery
description: >-
  Repeatable 5-phase playbook for scoping, building, evaluating, shadow-testing,
  and shipping client AI agents to production (adapted from Anthropic's Dec 2026
  FDE methodology). Use when scoping a new client AI agent, designing acceptance
  criteria & messy-production evals, hillclimbing failure clusters, or planning
  shadow-mode and go-live rollout.
---

# FDE Agent Delivery Playbook

Use this playbook before and during any client AI agent build so scope, access, evals, and go-live sign-off are locked early instead of stalling the week before launch.

## Phase 1 — Prioritize & Readiness Gate (before writing code)

1. **Rule out simpler solutions first:** Plain code / deterministic workflow (n8n, SQL, scripts) beats an agent whenever rules are fixed. Only build an agent when multi-step orchestration + ambiguous judgment + verifiable output all pay off.
2. **Readiness check (every item named or has a firm date):**
   - **Systems & credentials:** source APIs/MCPs named, test env mirroring prod, read access to live prod data (ideally snapshottable).
   - **Process knowledge:** current SOP + edge cases experienced staff handle by instinct.
   - **People:** one business DRI who settles disputed cases + SME time booked weekly to grade outputs.
   - **Security & entitlements:** read/write boundaries and approval gates started Day 1, not pre-launch.

## Phase 2 — Discover & Lock Acceptance Criteria

Produce a concise **Agent Requirement Document (ARD)** covering: business problem & baseline metrics (volume, cycle time, current error rate), current vs reimagined workflow, MCP/tool surface (task-shaped tools, not raw 1:1 API mirrors), entitlements, and **written Acceptance Criteria locked before build**:
- **Accuracy targets** per risk tier (how measured + sampling coverage).
- **Critical errors** (short list the agent must never make / must always catch; weighted higher than false alarms).
- **Human-in-the-loop checkpoints** for high-risk or irreversible writes.
- **Living `spec.md`:** keep a short `spec.md` (5–15 lines) stating what the app/agent must do and what staging tests must check before every ship.
- **Escalation / override path** for cases the agent cannot handle.

## Phase 3 — Prototype, Real-Data Evals, Hillclimb & Shadow Mode

1. **Day-0 prototype:** Keep skills lean and point to working examples + shared UI/code primitives (`affectUI Pro`, existing helpers) instead of reinventing from scratch; demo to SMEs fast.
2. **Golden eval dataset (pairs with `/claude-api` `build-eval.md` & `eval-audit.md`):**
   - Build from **frozen, messy production snapshots** (never rely on cherry-picked or synthetic data past Day-0).
   - Match real production proportions (common paths + edge cases + hard variants).
   - Store **rationale**, not just pass/fail labels.
   - Version-lock the hillclimb set and keep a **frozen held-out test set** never used during tuning.
   - Use deterministic code graders wherever checkable; SME-rubric model graders for judgment calls.
3. **Cluster before patching (hillclimb loop, pairs with `eval-hillclimb.md`):**
   - Run full set -> inspect full traces (tool calls + outputs) -> **cluster root causes** -> patch the **most common failure mode first** (never whack-a-mole the last single case) -> re-run full set to verify gain and zero regressions -> check held-out set before release.
4. **Production shadow mode:** Run on live cases alongside the existing team without acting on outputs. Grade both on the same rubric, measure real cost/latency, and add every miss to the golden dataset.

## Phase 4 & 5 — Go Live & Sustain

- **Mechanical go/no-go:** Measure shadow-mode evidence against the Phase 2 locked bar; confirm a single named decision owner, rollback trigger, and runbook.
- **Phased rollout:** Launch on the highest-scoring case types first; relax human review only as live QA proves stability.
- **Keep agent & SOP in sync:** Every live fix or SME correction becomes a quick regression check + golden eval case (`CORRECTIONS.md`) and an SOP update. Re-run the frozen eval suite on every prompt, tool, or model upgrade.
- **Keep apps fast:** Never leave slow live DB/API queries blocking page load — move from live query → cache → scheduled refresh/materialized view.
- **Blind preference tuning (`ab-vote`):** Use `ab-vote` for one blind A/B pass when choosing between prompt, UI, or output variants instead of slow "make it better" loops.
