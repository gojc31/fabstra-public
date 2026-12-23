---
name: speed-pass
description: "Measured latency and resource pass: real profiling, before/after benchmarks and proof nothing broke, for web apps, APIs, scripts and pipelines. Use on \"100x faster\", \"massively improve\", bloat or slow pages/APIs."
---

# Speed pass

Make it faster, prove it with numbers, and prove nothing else changed. You already know the usual fixes; this skill covers the measuring and the proof.

- **Standard:** a slow page, app or API. Run steps 1-6.
- **Deep Mode:** "100x faster", "massively improve", or cutting CPU, RAM, storage or bandwidth. Same steps, plus: aim for 100x and up to 99.9% less resource use where physics allows, look for structural wins nobody asked for, and repeat steps 3-5 until gains are marginal.

If the user asks only for advice or an audit, do steps 1-2 read-only and include how you would measure each fix.

## 1. Baseline

Name the stack and commit. Run the project's own gates and list failures that already exist. Freeze a repeatable benchmark on a real or realistic workload before editing, and record the starting numbers. [reference/measure.md](reference/measure.md) says what to count and why local wall-clock misleads.

## 2. Find the cost

Profile first, then read the code on the hot path. Rank fixes by measured or counted cost, with `file:line`. Say what you would leave alone and why. Anything that changes a policy goes to its owner as a question with numbers: caching beyond one request, data freshness, durability, retention.

## 3. Build one slice

Read [reference/traps.md](reference/traps.md) and any matching file in `reference/stacks/`. One slice is one reviewable change, smallest blast radius first, with no new dependency or production schema change unless that is its whole point.

## 4. Measure again

Same workload, same machine, before and after, on every axis the project touches. Keep a slice only if it clearly beats noise; otherwise revert it. Report only numbers you measured, label estimates as estimates, and say when a result is inconclusive.

## 5. Prove nothing broke

- Gates match the step 1 baseline.
- **Rewrites and algorithms:** old and new give identical output and side effects on 200+ seeded or sanitized inputs, edge cases included (`~/.agents/skills/harden/references/modes.md`, "Differential Testing").
- **Changed exports:** rule every call site `UNCHANGED`, `CHANGED` or `UNVERIFIED` with `file:line`.
- **Web apps and APIs:** run `scripts/crawl.py` over every route on base and branch, restarting the server between, and compare statuses.
- Run the repo's `verify` skill if it has one, and add a fast budget check so the gain sticks.

## 6. Report

Before/after table, what you tried and reverted, behaviour changes, open policy questions, and the limit that now holds. Use one commit per slice. Commits and pull requests follow the current approval rules (in Claude sessions the user's 2026-12-24 standing go covers them once tests and required review pass); history rewrites always wait for the user's go.

When a project teaches a trap that holds across stacks, add it to `reference/traps.md`; stack-specific ones go in `reference/stacks/`.
