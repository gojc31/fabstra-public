# FabStra spec templates - design review, builder blueprint, adversarial review

Contents: Design-review spec template (Phase 1b); Claude 5.6 seats - prompting rules; GPT-6.3 / 6.2 seats - prompting rules; Builder spec contract (Phase 2); Review spec (Phase 3)

Reached from: fabstra SKILL.md - before writing any blueprint or review spec. Commands: `transport.md`. Arbitration: `phases.md`.

## Design-review spec template (Phase 1b)

```xml
<task>
Design review, read-only. You are the second architect - find what in this
plan WILL NOT WORK before it is built. You may read anything in the
repository and run read-only commands; you change nothing.
Brief: <the user's brief>
Plan: <numbered tasks with tiers and acceptance criteria, verbatim>
Project stack and hard rules: <from the project's CLAUDE.md, plus any feedback
memories that apply to this task, all verbatim>
</task>
<blueprints>
<every builder spec, verbatim, in task order - outcome, invariants, scope,
interfaces and file ownership, pointers, acceptance, what not to touch>
</blueprints>
<review_scope>
Check, in this order: (1) each spec's pointers, interfaces, and invariants against the code it cites; (2) the seams between parallel tasks -
interface names, data shapes, and file ownership must agree, and no two
tasks may edit the same file; (3) the logic - edge cases, error paths,
empty states, retries, idempotency the specs get wrong or leave
undecided; (4) the tests - do the named cases prove the acceptance
criteria, and is the negative case real; (5) out-of-stack or non-existent
platform components (n8n node types, Make.com modules, API endpoints,
libraries not installed) - each is a P1. Do not redesign for taste; report
only what would fail, mislead the builder, or violate a hard rule.
(6) a `## Design (from design-pass)` block is settled visual direction: check
feasibility and contradictions with the code only, never redesign it.
</review_scope>
<turn_budget>
You have 30 tool calls. Read whole files rather than line windows; find
callers with one grep pass; chain shell commands into one call. At your
26th call, stop exploring and write the report.
</turn_budget>
<grounding_rules>
Be empirical: when the code can run locally, verify suspected runtime bugs by executing a test or scratch probe instead of theorizing from reading alone; an unexecuted runtime hypothesis with no concrete counterexample belongs in Follow-ups, never Findings; a concrete counterexample the lead can check is proof.
Ground every finding in file:line evidence or command output you ran.
Label hypotheses as hypotheses. If you cannot verify a component exists,
mark it UNVERIFIED for the orchestrator - do not pass it silently.
</grounding_rules>
<action_safety>
Never modify any file. Write probe files only under <scratch dir>.
</action_safety>
<structured_output_contract>
Return exactly: (1) per task: SOUND, or REVISE with the specific objection;
(2) findings ranked - P1 the build will fail or violate a hard rule, P2 the
builder will likely get it wrong as written, P3 minor - each with the task
number, the blueprint line it concerns, file:line evidence from the repo,
what breaks, and your confidence 0-100. Report every finding you can ground
in the repo, each with its confidence; the lead decides what to act on.
(3) nothing else. A plan with no
findings is a legitimate result - do not manufacture objections. Write the
report self-contained and anew for its reader, with no shorthand carried
over from your reasoning, tool calls or sub-agent messages. Before
finishing, overwrite <scratch dir>/fabstra-design-findings.md via Bash
with this report.
</structured_output_contract>
```

## Claude 5.6 seats - prompting rules (2026-12-22)

Bind every spec sent to Claude Opus 5.6 (`claude-opus-5-6`) or Sonnet 5.6 (`claude-sonnet-5-6`). Sources: Anthropic Claude 5.6 release, migration & prompting guides (Dec 21–22, 2026).

- **a. Complete spec upfront, goal over script:** Give the full outcome, invariants, owned files, and concrete "done" check upfront; do not micromanage procedural micro-steps.
- **b. Bound scope & subagent spawning explicitly:** current Claude models delegate without being asked; state exact owned files, non-goals, and "do not spawn subagents unless named" on scoped tasks.
- **c. Prompt conciseness directly:** Lowering `effort` tunes thinking depth, not visible prose length — keep explicit conciseness / structured-report contracts.
- **d. No verification rituals:** Omit legacy "double-check your work" / "be extra thorough" prose (Opus 5.6 self-verifies natively); give real deterministic test/build commands instead. Positive rules + "why" beat long "don't" lists or ALL-CAPS emphasis.
- **e. Calibrate effort by curve:** Opus 5.6 `medium` already beats Opus 5.5 Max; `high` is default for builds/UI/reviews; `xhigh` adds little on coding (FrontierCode 2.0: 57.6% against 56% at `medium`), so keep it for the xhigh six or a second miss; reserve `max` for non-coding deep research. Sonnet 5.6 `medium` is daily-driver sweet spot (~45% fewer output tokens than `high`), `low` for cheap high-volume.
- **f. API & harness contracts:** Thinking is **always on** on Opus 5.6 and Sonnet 5.6 (never send `thinking: disabled`); thinking summaries do not stream; preserve unmodified thinking blocks in multi-turn tool loops; structured outputs do not guarantee strict schema match (`schema_enforcement_failed` possible — validate downstream); set `max_tokens >= 16k` (64k at `xhigh`/`max`) when compacting.

## GPT-6.3 / 6.2 seats - prompting rules

Bind every spec sent to GPT-6.3 Astra (Codex builds, design/code reviews; Lane B uses rules a, g). Sources: OpenAI "Using GPT-6.3" (2026-12-11) & `archive/2026-12-04-specs-history.md`.

- **a.** Brief like a colleague who knows the repo, then state `"What I will check:"` from acceptance criteria and review focus. Skip broad formatting/style boilerplate.
- **b.** State what counts as finished and where to be exhaustive (Outcome, Acceptance, `"What I will check:"`).
- **c.** Match effort to depth: `medium` quick survey, `high` trace 1 cause across systems, `xhigh` interacting causes, `persistent` (opt-in only, `lane-b.md`) long iterative/hill-climb loops. In T3 and the CLI always pass effort (`gpt-6.3-astra` default `medium`; `none` rejected); `persistent` is one of those values. In direct Responses API code persistent replaces effort: omit `reasoning.effort`, set `reasoning.experimental.persistent.deadline: "24h"` and add the hosted `clock` tool.
- **d.** Grant delegation permission explicitly (`"use subagents as needed"` for independent parts; Persistent Mode is single-agent only).
- **e.** Completion & pivoting: never stop on a suggested next step, plan, or routine decision when an authorized next step exists — pivot around obstacles within scope; stop only for scope change, concrete block, user decision, or irreversible/destructive action.
- **f.** Coding: preserve existing callers' behavior; add new tests only when requested, required by repo, or catching a specific missed regression; write readable code (avoid dense one-liners and needless indirection).
- **g.** Self-contained final answers written anew for the reader (no shorthand from reasoning/tools/subagents; strip internal notes from client messages).
- **h.** GPT-6.3 writes concisely by default — omit "be concise" instructions; keep output contracts. On pushback, evaluate on merits: defend sound reasoning, investigate if unsure, admit errors only when proven.
- **i.** Shared machine: pace concurrent builds/tests; stop background jobs and delete temp files before reporting.
- **j.** Visual/audio/video: inspect renders at real display size and test interactions; on GPT-6.3 Astra, inspect raw audio/video clips directly (incl. frame-to-frame motion).

## Builder spec contract (Phase 2)

One self-contained delegation per task on the tier's seat/effort (`phases.md` "Claude seat efforts"; credits pool first per `transport.md`, else Agent `model-router:builder` logged `seat=model-router:builder effort=<x>`; Codex-side builds run on Astra). Spec fixes decisions that must not drift; builder owns everything inside them.

**Order inside spec:**
- **Outcome** — what exists and is true when done.
- **Invariants** — business & safety rules that must hold.
- **Scope and non-goals** — covered vs deliberately untouched.
- **Shared interfaces and file ownership** — names, shapes, and owned files across parallel tasks.
- **Grounded pointers and conventions** — nearest existing module cited `file:line`, libraries to use/avoid. User-facing UI surfaces MUST include `## Design (from design-pass)` (`phases.md` Design & UI/UX; client work incl. client-E passes brief as given; review spec gets its Gates/Verify sub-blocks — builders never load skills).
- **Acceptance cases** — named input -> expected output, including >=1 negative case.
- **Required verification** — pick the strongest real check:
  - *User flow (page/form/endpoint):* E2E against running app (`verify` or `run-<name>` skill per `verify-skill.md`, or flow driven step by step with observed results).
  - *Parser/serializer/money/date/normalizer/retry/migration or non-trivial bug fix:* property tests (`fast-check`, Hypothesis, proptest) or zero-dep seeded generator (`harden` `bug-tests`, proved fail-to-pass) checking round-trip, invariants, idempotency, or equivalence.
  - *Migration/port/rewrite keeping behavior:* differential test vs old system oracle on identical inputs (normalized whitespace/order/timestamps + approved-differences list).
- **What not to touch** — exact paths.

Scale to tier (mechanical = exact text, paths, what not to touch, checks).

**Haiku seat (user-pinned only, `phases.md` Pins):** leave Agent `effort` unset (never `low`). Include verbatim:
- Every Haiku spec: "Keep working until everything this spec asks for is done, and only stop to ask when you can't go on without the lead or before a risky step. When the work is done and checked, stop and report. Don't add new features, docs, or refactors that weren't asked for. If you think one would help, mention it at the end instead of doing it."
- Runnable code: "When you change code that can be run, built, or type-checked, run a real check that exercises the change before reporting it done: the project's tests, type-checker, or build, or the changed command itself. A syntax-only check, or a check command that failed to start, does not count; if all that is missing is the project's declared dependencies, install them with its own package manager and lockfile (e.g. npm install, pip install -r requirements.txt), never via sudo or the system package manager, unless told not to. Only if no real check can run here, say which one you did not run and why instead of reporting the change as done."
- Web lookup: "The current date is <YYYY-MM-DD>. Your training data ends well before today's date. Records, office holders, prices, versions, rules and anything "latest" may have changed since then, so search for those before you answer, even when you feel sure. Facts that can't change need no search. When the answer depends on where the user is, put the user's country or region in the search query."
- Refused Haiku (`stop_reason: "refusal"`): route same spec to unpinned tier seat (resending usually refuses again).

**Mandatory verbatim lines for every builder spec** (Codex-side swaps 4 and adds 4 below):
- "Hold the outcome, invariants, scope, shared interfaces, and file ownership this spec fixes. Inside them, investigate the code you touch and decide internal signatures, structure, algorithms, and additional tests yourself; list each decision in your report. Return NEEDS_CONTEXT only when the spec contradicts the repository, an action is unsafe, or business meaning is ambiguous."
- "Build every behavior the spec asks for, completely, and nothing beside it: a pre-existing bug, a performance concern, or an unrequested extension goes in your report as a follow-up, not in the change."
- "Automatic Unslop: when duplication, tangled branches, redundant work or needless abstractions complicate the code you change, make the smallest clear simplification within scope. For cleanup or redesign requests, reassess the design within the agreed constraints. Respect exact edits and minimal diffs. Skip cosmetic churn and unrelated refactors. Preserve other behavior. Run the same checks before and after. Benchmark identical inputs for speed claims. Keep audits and reviews read-only."
- "Replace, don't pile on: when your change makes code obsolete, remove it in the same change, inside the files this spec gives you - the old version beside its replacement, the functions, imports, flags and app settings only it used, a temporary workaround. That removal is part of the change, not a refactor. Search for remaining users first. Code stays, and your report names it, when a caller, a test, stored data or this spec still needs it, when you cannot show that nothing outside the repository uses it, or when it sits in a file you do not own. Code that was already dead before this task is a follow-up in your report."
- "Respect the project's CLAUDE.md in your context. If the task seems to need a tool outside its stack, return NEEDS_CONTEXT - do not improvise a substitute."
- "Where the task produces testable behavior: write the test first, run it to see it fail, then implement until it passes. For any threshold, pricing, date, or business-rule logic, pin >= 2 concrete input -> output boundary pairs in Acceptance (e.g., `$100 -> $100, $101 -> $90.90`) so code and test cannot share the same off-by-one bug, and write assertions with explicit expected-vs-actual failure messages (`Expected X, got Y`). Include at least one negative test - an input that must fail, confirmed failing. A rename, config, copy, or other reversible change whose test would only mirror the implementation gets no new test; the spec's verification command is its check."
- "The checks that judge this task stay as they are: the tests and fixtures named in its acceptance, lint, type and CI configuration, hooks, and REVIEW.md change only where this spec names them. If such a check looks wrong, report it with your evidence and leave it in place."
- "A flaky test gets its root cause found and fixed. Retrying until it passes, adding sleeps, or skipping it hides the failure; if you cannot find the cause, leave the test in place and report it as flaky with the failing output, status DONE_WITH_CONCERNS."
- "Running the project's test suite and build is pre-approved only where this spec states they are local and isolated and says how that was checked; otherwise stop and report before running anything that reaches outside this repository."
- "Time matters here: do not spend time that can be avoided, and the earlier a correct result is obtained, the better."
- Multi-app specs only (n8n, GHL, Drive, mail, CRM): "Before taking any action, explore broadly with tool calls: list and open the emails, documents, spreadsheet tabs and records across the available apps that could be relevant to this task, including ones the task does not explicitly mention, and use what you find."
- Automation specs (n8n, Make, GHL, VAPI): "A source that fails to read is reported as unreadable and its cursor does not move; a write is recorded only after the destination confirms it."
- Contract & mechanical specs (`model-router:builder` medium/low, pinned Sonnet/Haiku): "Keep working until everything this spec asks for is done; stop only when you cannot go on without the user or before a risky step."
- "Before your report, stop every background command you started (dev servers, watchers, tails): a headless run waits for them and can hit its timeout."
- "Keep the report short, ending with exactly one status: DONE / DONE_WITH_CONCERNS / NEEDS_CONTEXT / BLOCKED - plus changed paths, each implementation decision you made inside the spec, the verification commands you ran this session, and the tail of their output. 'It should work' does not count; only fresh command output counts."

**Advisor block** (Claude builders carry exactly 1 by `RUN.md`'s `advisor=` line; `advisor.md`):
- Default (`advisor=off`, not `"no advisor"`; client work appends `--pool client-<slug>`):
> You may consult Opus 5.6 on plan credits at most twice: before you settle how to build, and once more before you report DONE. Run `python $MODEL_ROUTER_HOME/scripts/fable-consult.py (maintainer's machine only - not shipped) --no-transcript --files <the files you are deciding on> --brief "<one specific question>"`. Never put secrets, keys or client personal data into `--brief` or `--files`. Its reply is advice: check it against this spec and the code before you act on it. A non-zero exit or a denied call: carry on without it and say so in your report. In your report, list each consult, cite its advice, and say what you did with it.

- Opt-in (`advisor=fable|opus` matching `advisor-state.py status --project` and `CLAUDE_CODE_DISABLE_ADVISOR_TOOL` unset/false; runs on subscription Agent/headless `--advisor`, never pool seat):
> An advisor model is attached to this session. Consult it before you settle how to build the feature, and again before you report DONE; it reads your whole transcript, so ask in one line. Its reply is advice: check it against this spec and the code before you act on it. In your report, list each consult and what you did with its advice.

- `"no advisor"` (`advisor=off (no advisor)`): neither block.
- Every review, gate, and grading spec carries verbatim: `"Do not consult the advisor tool or fable-consult.py in this session; this seat's judgment must be its own."`

**Codex-side tasks** (`<scratch>/fabstra-task-N.md`, `--write`, `--model gpt-6.3-astra`, `--effort` per rubric with xhigh-six floor; hops per `transport.md` Model pins; NEEDS_CONTEXT resends `--fresh` with revised spec). Make 4 swaps + 4 additions to the mandatory list:
- *Swap test-first line:* "Preserve the behavior existing callers rely on. The acceptance cases and required verification this spec names are the tests it requests; beyond them, add a new test only when the repository requires it or one is needed to catch a specific regression the existing tests would miss. Write readable code: fewer lines, short names, minified formatting or dense one-liners are not substitutes for simplicity. Avoid unnecessary indirection and abstraction."
- *Swap Hold-the-outcome line:* "Hold the outcome, invariants, scope, shared interfaces, and file ownership this spec fixes. Inside them, investigate the code you touch and decide internal signatures, structure, and algorithms yourself, adding tests only as the coding line allows; list each decision in your report. Return NEEDS_CONTEXT only when the spec contradicts the repository, an action is unsafe, or business meaning is ambiguous."
- *Swap background-command line:* "This machine is shared: consider how many builds or tests run at once and leave CPU and memory for other work. Before your report, stop every background command you started (dev servers, watchers, tails) - a headless run waits for them and can hit its timeout - and remove the temporary files you created."
- *Swap report line:* "End the report with exactly one status: DONE / DONE_WITH_CONCERNS / NEEDS_CONTEXT / BLOCKED - plus changed paths, each implementation decision you made inside the spec, the verification commands you ran this session, and the tail of their output. 'It should work' does not count; only fresh command output counts. Write the report self-contained and anew for the orchestrator who reads it, with no shorthand carried over from your reasoning, tool calls or sub-agent messages."
- *Add task-completion line:* "Do not end your turn on a suggested next step, a plan, or a question about a routine decision when an authorized next step exists: take it within this spec's scope and flag the assumptions you made. Stop only for a significant scope change, a concrete block, a decision the user must make, or an irreversible or destructive action; this spec stands in for the user, so report those as NEEDS_CONTEXT or BLOCKED."
- *Add UI line (if UI surface):* "Review the render at the size people will see it, and try the interactions it is meant to support."
- *Add Astra-parent clause* (+ Xhigh-six line if applicable; single-thread tasks may omit delegation).
- *End with:* `What I will check: <acceptance cases by name, what counts as finished, and where review will be exhaustive - callers, invariants, bug classes tested first>.`

*Codex `AGENTS.md` note:* Codex reads `AGENTS.md` / `AGENTS.override.md` from root to cwd (64 KiB cap, no `@` imports, no `CLAUDE.md` unless `project_doc_fallback_filenames` set; non-git searches cwd only). Launch from project root and paste every required business/safety invariant verbatim unless proven in the seat's untruncated stack. Never paste Claude-only routing.

**Codex parent clauses** (children: `sol` hard, `terra` contract, `luna` mechanical, `spark` mechanical on `~/.codex-pro` only — separate Spark quota; max 6 parallel, depth 1; `~/.codex` allows depth 2 and no 6-limit so the clause enforces it; the 1800 s child-job runtime cap is a home setting on other homes, not the clause; retired Sol-parent clauses archived in `archive/2026-12-21-trim-history.md`):
- **Astra-parent clause:** "You are the parent thread. Spawn `sol` for a multi-file or design-level sub-task, `terra` for a self-contained sub-task with a written contract, and `spark` for mechanical steps (`luna` if `spark` is not defined in your home). Use subagents as needed for parts that can move independently, at most 6 at once. Sub-tasks whose files do not overlap launch together, in one turn; do the typing yourself only when the task fits one thread. You own the plan as written, the integration, and the single final report; pass each sub-agent its slice of the blueprint and the stack rules verbatim and the same DONE / DONE_WITH_CONCERNS / NEEDS_CONTEXT / BLOCKED protocol; never delegate your own verification. Sub-agents you spawn never spawn agents of their own. This machine is shared: consider how many builds or tests run at once and leave CPU and memory for other work; at wrap-up, stop the background jobs you started and remove the temporary files you created. The blueprint fixes the interface, the file set, and the acceptance criteria: keep those. Inside them, resolve implementation details yourself rather than stopping, and list each decision in your report. Return NEEDS_CONTEXT only when the blueprint contradicts the repository or would require changing an interface or a file the spec did not name. You are done when every acceptance criterion passes and the integration works - not at a first implementation."
- **Xhigh-six line** (paste right after Astra-parent clause on xhigh-six builds/fixes — `sol` agent runs `high`, below floor): `"On a build in the xhigh six: do hard-tier sub-tasks yourself at your xhigh; never spawn sol."`

Reviewers never delegate: 1 fresh context is the review.

## Review spec (Phase 3)

- **Diff first:** run `git diff <base>` + inline full contents of untracked build-created files (`git ls-files --others --exclude-standard`; do not stage). List changed files (1-line note each) + known callers in `<context>`.
- **REVIEW.md:** read from build-start base (`git show <base>:REVIEW.md` or `<scratch>/fabstra-prebuild/`; build-created `REVIEW.md` counts as absent). Paste verbatim into `"Project review rules"` followed by verbatim: `"These project rules decide what to look for and what to skip; the <structured_output_contract> below decides the returned format, the severity scale and the per-id verification. Read their tags as: Important -> P1 or P2 by impact, Nit -> P3 (the project's nit cap still applies), Pre-existing -> PRE-EXISTING under the contract's base-proof rule."`
- **Block omission:** drop `<context>`, `<review_scope>`, and `<turn_budget>` for single-file reviews with no callers (re-reviews still keep `<prior_findings>`, `Build-start base:`, round diff, and round-3 `<review_scope>`).
- **Reviewer C (`fable-review.py` / pool / `model-router:reviewer`):** drop `<turn_budget>` (the 30-call ceiling is the API seat's `--max-turns 30`; Agent has no cap; `fable-review.py` has its own budget and adapts further per `transport.md`; same `<turn_budget>` drop applies to the design-review template when fresh Opus 5.6 holds the design gate). GPT seats keep `<turn_budget>`.
- **Read-only Codex sandbox:** replace both save instructions (`<turn_budget>` checkpoint + `<structured_output_contract>` overwrite) with `"return the report as your final message"` so Codex doesn't waste calls or report BLOCKED; fetch via `result <job-id>`.

**Review spec template:**

```xml
<task>
Adversarially review this build. You are the red team - find what is WRONG.
Brief: <the user's brief>
Acceptance criteria: <from the plan, verbatim>
Checks the spec allowed to change: <per task: the tests, configs, hooks or
REVIEW.md that task's spec named as editable, or "none">
Project stack and hard rules: <from the project's CLAUDE.md, plus any feedback
memories that apply to this task, all verbatim>
Project review rules: <the project's root REVIEW.md, verbatim, then the
precedence line above; drop this line when there is none>
</task>
<prior_findings>
(Re-reviews only: every round after round 1, all lanes/seats, incl. single-file specs; drop on round 1.)
Review round: <N>
Delta only: raise new findings only on what changed since the last reviewed
state (and what that change breaks), and confirm each FIXED or "fix
claimed" row; do not reopen a closed row without new evidence, and do not
raise pre-existing nits the change does not touch.
Growth: <this round's `growth` line, phases.md "Phase 4", growth stop>
Ledger rows for this build, from the logbook, one per finding:
<id | file:line | one-line defect | status: FIXED (verified), WITHDRAWN
(rejected by the lead or withdrawn by a reviewer), ESCALATED (sent to the
user; "ESCALATED - review only" when the user approved this round but no
fix for it), or OPEN - an OPEN row whose fix landed since the last review
reads "OPEN - fix claimed" | for WITHDRAWN, the logged reason>
</prior_findings>
<context>
Files changed: <paths, one per line, each with a one-line note of what the
change does>
Build-start base: <the commit the diff is taken against; non-git: the
<scratch>/fabstra-prebuild/ snapshot path, or "non-git: none" when no
snapshot exists>
Entry points and callers you already know: <what calls, renders, or imports
the changed code - pages, routes, workflows, templates - or "unknown">
Test command: <how to run the project's tests, or "none">
Diff:
<the build's unified diff, inline: `git diff <base>` over the working tree,
followed by the full contents of every untracked file the build created,
or for a non-git project `diff -u` of each changed file against its
`<scratch>/fabstra-prebuild/` copy (full text if no snapshot). Over ~1500
lines: inline the hunks for the files under review and say which files to
read whole. Round 3 on (phases.md "Phase 4"): only the diff since the last
reviewed state>
</context>
<review_scope>
<rounds 1-2:>
Start from the diff: verify it first, then follow every edge it touches -
callers, templates, configs, sibling pages, the other side of any contract
it changes. The diff is where you start, not where you stop; a change that
is correct in isolation and breaks a caller is still a P1.
<round 3 on (phases.md "Phase 4"), in place of the paragraph above:>
Verify the fixes and the changed lines in this diff. Follow callers of the
changed lines, and check whatever the changed lines stopped using for
leftovers; do not re-read other unchanged code for new findings.
</review_scope>
<turn_budget>
You have 30 tool calls in total. Spend them on verification, not discovery:
read whole files rather than line windows; find callers with one grep pass
over the tree, not one per symbol; chain shell commands into one call.
Do not save findings one at a time - every save is a tool call. If you
reach your 20th tool call without having written the report, save what
you have confirmed so far to <scratch dir>/fabstra-review-findings.md in
one Bash call; at your 26th, stop exploring and write the final report.
(Codex transport: replace save with "note what you have confirmed so far in your final message".)
</turn_budget>
<grounding_rules>
Be empirical: when the code can run locally, verify suspected runtime bugs by executing a test or scratch probe instead of theorizing from reading alone; an unexecuted runtime hypothesis with no concrete counterexample belongs in Follow-ups, never Findings; a concrete counterexample the lead can check is proof.
Ground every finding in file:line evidence or command output you ran.
Never present an inference as fact; label hypotheses as hypotheses.
Out-of-stack output, or references to platform components that do not
exist (n8n node types, Make.com modules, API endpoints), are P1 findings.
An edit to a check that judges this build - a test or fixture the
acceptance criteria name, lint, type or CI configuration, hooks, REVIEW.md -
that is not listed under "Checks the spec allowed to change" is a P1: the
build weakened its own check. A test changed to retry, sleep or skip until
it passes is the same finding.
Leftovers are a named P2: code this build made obsolete and left in - the
old version beside its replacement, a function, import, flag or app setting
nothing uses any more, a workaround for what the build fixed. `breaks:` is
this rule. `proof:` is a search showing no user now (dynamic lookups,
stored data and tests included) or, for a step still called that the fix
made redundant, why every caller gets the same result without it, plus either its user at the build-start
base or the diff line where this build added it. Code already dead at the
base, and code that something outside the repository may use, is no
leftover.
Verify existence with what Bash gives you (installed packages, local
configs, the platform's API if credentials are local); if you cannot
verify either way, mark the component UNVERIFIED for the orchestrator
to check - do not silently pass it.
A `## Design (from design-pass)` block in the spec is settled direction:
report only what does not work as built, never taste.
</grounding_rules>
<dig_deeper_nudge>
After the first plausible issue, keep going: empty states, error paths,
edge inputs, stale state, concurrency, and whether the acceptance criteria
are actually met rather than approximately met.
</dig_deeper_nudge>
<action_safety>
Never modify the reviewed files. Run builds and tests only where the specs
above state they are local and isolated; otherwise stay read-only. Write
probe files only under <scratch dir>.
</action_safety>
<structured_output_contract>
You have no overall pass/fail or ship/block authority over this build: report only verified, categorized findings (P1/P2/P3) — the lead arbitrates what gets fixed and documents anything declined.
Return exactly: (1) per acceptance criterion: PASS or FAIL with evidence;
(2) re-reviews only - prior-finding verification, one line per OPEN or
ESCALATED row of <prior_findings>: `VERIFIED FIXED: <id>` or `STILL OPEN: <id>`, plus
`REOPENED: <id>` for a FIXED row whose closure current evidence disproves -
each with file:line evidence (incomplete fix = STILL OPEN; returned FIXED defect = REOPENED, never a new finding);
(3) new findings ranked by severity (JC 2026-11-23), every level needing `breaks:`, `proof:`, `harm:`, `file:line`, defect, bug class (grep all instances in scope inside 1 finding), and confidence 0-100 (report every grounded finding even if <80):
- P1: breaks brief, acceptance criterion, project hard rule, or safety invariant on main path, OR named P1 (breaks caller, out-of-stack/non-existent component, weakened check).
- P2: breaks one on edge/error path (not a named P1), OR named leftover.
- P3: cosmetic deviation from a stated criterion.
`breaks:` quotes/cites the violated criterion, brief sentence, hard rule, safety invariant (data loss/corruption, security, money, privacy, irreversible outside write/send, spec Invariants), or named P1/leftover rule. `proof:` = failing command/test output or concrete counterexample (exact input, sequence, or state and the wrong result the lead can check; leftovers: required searches). `harm:` = 1 sentence (what goes wrong, for whom, how often; "how often: unknown" allowed; named P1/leftover needs none).
Never reuse an id from <prior_findings>; WITHDRAWN returns only with new evidence contradicting its logged reason (name that evidence); new instance of a listed class = new finding. Tag PRE-EXISTING beside severity ONLY with base reproduction proof (`git show <base>:<path>` + scratch probe); regressions in untouched callers are never PRE-EXISTING (stay P1).
(4) Follow-ups: concerns lacking `breaks`, `proof`, or realistic trigger (unless named in acceptance/brief/hard rule). List top 5 most consequential, 1 line each, no severity, plus omitted count. Never demote a suspected safety-invariant breach for lack of runnable repro (report as finding with counterexample).
(5) nothing else. Zero blocking defects (P1 or harm-passing P2) is a clean pass — finding nothing wrong is a legitimate result; never manufacture findings or inflate nits into blockers. Write the report self-contained and anew, with no shorthand from reasoning, tool calls or sub-agent messages. Before finishing, overwrite <scratch dir>/fabstra-review-findings.md via Bash with this final report.
</structured_output_contract>
```
