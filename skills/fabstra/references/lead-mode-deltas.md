# Lead mode deltas - Lane B, transports, Gemini seats, Build cases

Reached from: lead-mode.md - the seat rubric row for Lane B, the Gemini seats line under the seat rubric, the first Codex launch, the Build section (a UI surface or a CODEX task), and the model notes before Gate 1

## Lead mode delta - Lane B (Astra solo)

lane-b.md is the text; on a Lead-mode session only this differs.

- You do not build in this lane: Astra designs and codes from your brief; you
  keep the gates, the user, and the report. Write the brief after Gates 1 and
  2; its nearest-pattern pointer comes from your Gate 2 reads.
- The Design block comes as in lead-mode.md, Build (in-session on Opus 5.6, else
  `model-router:designer` with a `Pass:` marker).
- Astra's REBUTTED answer in part 5(b) is its one rebuttal; you do not rebut
  on its behalf.
- Part 5(d): you take a fix yourself only when it needs something the solo
  session cannot reach (a plugin skill with `disable-model-invocation`, a
  Claude-only MCP tool); log it, and it is re-reviewed or verified under
  lane-b.md part 5(e), the one trigger and confirmation rule (review cap:
  phases.md "Phase 4").

## Lead mode delta - transports

transport.md and quota.md are the text; on a Lead-mode session only this
differs.

- Resolve the companion before the first Codex launch instead of trusting
  the pinned version segment:
  `C=$(ls -d ~/.claude/plugins/cache/openai-codex/codex/*/scripts/codex-companion.mjs | sort -V | tail -1)`.
- A Codex-column fix is its own launch: `<scratch>/fabstra-fix-<name>.md`
  (the fix delegation from lead-mode.md "After the review", assembled per
  specs.md "Codex-side tasks" - its GPT-6.2 swaps and additions, the parent
  clause of the model that actually runs as parent and the "What I will
  check:" line included - plus stack rules and status line) opening "Fix
  task. You are the parent thread, implement the fix it specifies, delegating
  by tier, and report the status line.", sent with `--write --prompt-file`.

## Lead mode delta - Gemini seats

pro-consult.md, "Gemini consult - the build-sheet seat", is the text; in
Lead mode the lead launches and verifies each one.

- Hydrogen quick check: small change -> on the diff after the build;
  contained change -> on its RUN.md plan before the build; advisory, never
  replaces the contained change's independent review.
- Reviewer G (Neon attack seat, Carbon spare; excluded builds too: Neon API only, redacted, no spare; thinking high on xhigh rows; in T3 only on t3-code.md's "Paid Reviewer G in T3" cases, Reviewer AG first): non-Gemini changes in real builds, in the same message as the review
  gate seat(s) of round 1 only (JC 2026-11-23); a re-review round launches no
  Neon seat, except Reviewer G as stand-in; its rows
  are OPEN findings you confirm against the code, and you supply or verify
  their `breaks` target, proof and harm before any fix (phases.md "Phase
  4", fix threshold); pro-consult.md, "Reviewer G". Round scope: phases.md
  "Phase 4" (rounds 1-2
  the full diff from build start, from round 3 the diff since the last reviewed
  state). The full diff, untracked new files included: specs.md "Review spec
  (Phase 3)"; a non-git project copies its source tree (no
  dependency folders) to `<scratch>/fabstra-prebuild/` before the first build
  starts (phases.md, "Growth stop").
- Gemini report check: a research or audit run whose report makes claims
  gets one, after the draft and before the report file and the chat report;
  each item is checked against a primary source and logged in RUN.md's
  "Pro consult" section.
- Hydrogen fix check: off by default; only when JC says "hydrogen fix", on a
  code-changing fix round that gets no re-review, after its smoke-gate re-run
  passes, on that round's diff (snapshot before the fixes launch).
- Reviewer G rows are OPEN findings (above). The other seats' items are
  `G<n>` leads you verify before they become findings; never Reviewer
  A/B/C, never a pass/fail, never a blocker.

## Lead mode delta - Build cases

- **Design block:** a UI surface gets its `## Design (from design-pass)` block first - on an Opus 5.6 session you run the `design-pass` skill; a Sonnet or Haiku session makes one `model-router:designer` call stating `Pass: INTERNAL`, or `Pass: CLIENT` with the brief as given, client-E included (JC 2026-10-31; no marker: designer.md infers it). It goes into the builder spec; its Gates and Verify sub-blocks go into the review spec.
- **CODEX tasks** go out as one job for the gate seat's thread: `<scratch>/fabstra-codex-<name>.md` holds those tasks verbatim and the stack rules, assembled per specs.md "Codex-side tasks" with the clause of the model that runs as parent; launch with `--write` (transport.md, plus its delta in "Lead mode delta - transports" (above)).
- **Schedule by READINESS, not by owner:** a task is ready when its whole DEPENDS ON chain has landed and none of it is blocked on the user. The first message launches every ready CODEX task as one job beside your first ready BUILDER work; the rest go out as their chains complete (later CODEX tasks as their own jobs).

## Model notes (for the model running this session)

- **Opus 5.6** (below the Orchestrate threshold) - one check per claim, no verifier
  subagents (the plan gate and review gate are the reviews). Status notes go with the next tool call; keep going until the
  acceptance criteria pass. Given a time budget, pace to it. Frontend
  without a design block falls back on generic defaults: run the design row
  first and name the patterns to avoid.
- **Sonnet 5.6** - keep going until the acceptance criteria pass; stop only
  when blocked on the user or before a risky step (it can ask more than
  needed, and at `low` it checks its work less). Build only what the plan names;
  extras are follow-ups. At xhigh or max do not start your own review rounds
  or reviewer subagents - the plan gate and review gate are the reviews. The
  hardest long-horizon work suits an Opus model better.
- **Haiku 5.5** - you are the mechanical tier. Send a hard task to the plan
  gate at once; a short draft plan is fine, the gate seat's plan review does the design. Do the mechanical parts exactly as specified and hand
  judgment calls to the senior seat (the run's gate seat through the
  design-gate transport; on `advisor=<model>`, the advisor first) or the user. With this long a prompt at
  low effort you may stop early or call a change done unchecked: keep going
  until the acceptance criteria pass, run a real check that exercises each
  change before reporting it, and build only what the plan names. Search
  before stating anything that can have changed since your training
  (versions, prices, "latest"). At xhigh a turn can end with the whole answer
  in thinking: always end on visible text.
