---
name: speed-pass
description: Latency and 100x resource optimization pass over any web app, API, CLI, worker, or pipeline - either the twenty (20-point web-performance checklist) or Deep / 100x Resource Mode (real-workload profiling, 100x speedup & 99.9% CPU/RAM/storage/bandwidth targets, non-obvious high-leverage wins, before/after benchmarks, regression guards, iterative ablation until gains are marginal). Use when the user asks to massively improve a project, make it 100x faster, cut CPU/RAM/storage/bandwidth, reduce latency, or speed up a slow site, page, or API. For a single known slow query or one component, fix it directly instead.
disable-model-invocation: true
---

# Speed pass

A speed pass has two modes:
- **Standard web mode (steps 1-7):** grades a web app or API against **the twenty**, fixes what the grades justify in reviewable **slices**, and proves each slice changed speed and nothing else. The twenty is the rubric, never the to-do list: most items come back "already handled" or "the platform's job", and saying so with evidence is a finding.
- **Deep / 100x Resource Mode (Xuanwo + Delusional Perf):** for *"massively improve"*, *"100x faster"*, or CPU/RAM/storage/bandwidth reduction asks on any project (web app, API, CLI, worker, or data pipeline). Runs the real-workload hill-climb loop below, using steps 1, 5, 6, and 7 for baseline, measurement, regression proof, and shipping.

The method is stack-agnostic. Step 1 identifies the stack; every later step uses that project's own router, database, build tool and test gates.

## Deep / 100x Resource Mode (Xuanwo + Delusional Perf)

Use this mode when the goal goes beyond standard web-checklist hygiene:

1. **Study real workloads first.** Before editing code, profile or inspect actual production/realistic workloads (hot paths, query shapes, payload sizes, allocations, disk/DB I/O, network round-trips). Capture a frozen, repeatable benchmark harness on real or sanitized representative inputs — never optimize guesswork or toy micro-benchmarks that miss real bottlenecks.
2. **Aim high and find non-obvious wins.** Target a **100x speedup** and **up to 99.9% reductions in CPU, RAM, storage, and bandwidth usage** where physics and requirements allow. Look past "the twenty" for high-leverage improvements the user would never think to ask for: algorithmic/complexity drops, streaming or zero-copy instead of full buffering, batching/pipelining, removing redundant serialization/copies/writes, compact storage or wire layouts, indexing, and precomputation.
3. **Benchmark before and after.** Measure every affected axis (latency/p95, throughput, CPU time, peak RAM/RSS, storage bytes & I/O, bandwidth bytes & request count) on the exact same frozen workload before and after each slice. See [reference/measure.md](reference/measure.md).
4. **Prevent regressions.** Every slice must pass the baseline gates, caller table, and regression proof: `harden` differential/invariant checks (200+ seeded inputs or sanitized fixtures for rewrites/algorithms), route crawl for web/API apps, and the repo's Poteto `verify` skill (real-user proof) when present. Add a fast perf/budget or invariant guard so gains stick.
5. **Iterate with skeptical ablation until gains are marginal.** Land changes in reviewable slices. Ablate or revert any change that does not clearly beat measurement noise or adds complexity without real payoff (use skeptical `gpt-6.3-astra` ablation / review when available). Stop once consecutive slices yield marginal returns (or only policy/architecture tradeoffs remain, which go to JC as a clear decision ask with numbers).

## 1. Baseline

Identify the stack: framework and rendering model (server-rendered, single-page, static, API-only), database and how it is reached, auth provider, host. Record the commit, confirm the working tree is clean, fetch the remote, and rebase onto the default branch (only on JC's go if that rewrites this branch's own commits). Run the project's own gates (type check, lint, tests, build) and write down every failure that exists before you touch anything.

Done when: you can name the stack in one line and the base commit, and every pre-existing failure is listed with proof it fails on the untouched base.

## 2. Audit the twenty

Launch four read-only audit agents in one message, each writing a full report to the scratchpad and returning a short summary. Give each its share of [reference/the-twenty.md](reference/the-twenty.md) and the stack line from step 1:

| Agent | Items |
|---|---|
| Server data flow | caching, computed results, N+1, waterfalls, streaming and skeletons, payload size |
| Database | indexes, N+1 at the query level, pooling, query-level pagination |
| Client | code splitting, lazy loading, images, minify, rerenders, debounce, render-side pagination, unused deps, deferred scripts |
| Measurement | build output, bundle contents, gate baselines, dependency check |

An API-only service drops the Client agent; a static site drops Database. Say which agents ran and why.

Done when: every one of the twenty has a **verdict** with file:line evidence - `fix`, `already handled`, `platform's job`, `not applicable`, or `needs a decision`.

## 3. Slice

Group the `fix` verdicts into slices, smallest blast radius first. A slice is one reviewable pull request: no new dependency, no schema change to production data, and no policy change unless that change is the slice's whole point. Everything tagged `needs a decision` goes into a written ask for whoever owns that decision, with the measured numbers attached.

Done when: every `fix` verdict sits in exactly one slice, and every `needs a decision` verdict names its owner.

## 4. Build one slice

Read [reference/traps.md](reference/traps.md) first, and the matching file in `reference/stacks/` if one exists for this stack. Hand the slice to the project's build flow; where an orchestrated build-and-review flow is installed, use it. Parallel tasks own disjoint files. Every memo or cache added in a speed pass lives for one request unless the owner of the data policy has approved longer.

Done when: the project's gates match the step 1 baseline exactly, plus any new guard the slice added, registered wherever the project registers guards.

## 5. Measure

Follow [reference/measure.md](reference/measure.md). Report counted things - queries per page render, bytes on first load - as before and after on the same data. State plainly when a measurement was inconclusive.

Done when: each change in the slice has either a before/after number or a verify script that failed on the old code and passes on the new.

## 6. Prove nothing broke

Two proofs, both required before a pull request:

- **Caller table.** For every changed or newly wrapped export, grep every call site and rule it `UNCHANGED`, `CHANGED`, or `UNVERIFIED` with file:line evidence. Give one reviewer at most seven exports; split wider scopes across reviewers running in parallel, and have each write its report early.
- **Route crawl.** Run `scripts/crawl.py` over every route on the branch, then on the base, restarting the server after each checkout. Diff status codes and error markers. [reference/measure.md](reference/measure.md) covers building the routes file and crawling behind a login.
- **Differential check (rewrites/algorithms).** When a slice rewrites a parser, planner, serializer, or query transform, run base vs branch on the same 200+ seeded inputs or sanitized fixtures (`~/.agents/skills/harden/references/modes.md`, "Differential Testing") and prove identical outputs and side effects.

Done when: every call site has a ruling, every route's status is identical on both sides or the difference is written into the pull request description, and the repository is back on the slice branch with a clean tree.

## 7. Ship

Commits, pull requests and any history rewrite (the fixup rebase and branch re-point below) happen only on JC's go. One commit per slice, with the verification summary and every known behaviour change in the message. Later slices stack: branch slice N+1 from slice N, open its pull request against slice N's branch, and retarget it to the default branch after slice N merges. Fold review fixes into their owning commit with `git commit --fixup` and `GIT_SEQUENCE_EDITOR=true git rebase -i --autosquash <base>`, then re-point the earlier slice's branch.

Done when: each pull request shows exactly one commit, its description lists every behaviour change the proofs found, and the owner of each `needs a decision` item has the written ask.

## Growing the skill

When a project teaches a trap that holds across stacks, add it to `reference/traps.md`. When it is specific to one framework, database or provider, add or extend a file in `reference/stacks/`, named for that stack.
