# FabStra Lead mode - the session model leads the build

Contents: Who does what; Seat rubric; The five gates; Standing habits

Reached from: fabstra SKILL.md - Lead mode (Sonnet 5.6, Haiku 5.5, or Opus 5.6 / Lane N below Orchestrate threshold, Gate 2; at or above -> Orchestrate mode, `phases.md`).

**Orchestrate threshold:** Independent tasks edit disjoint files and neither needs the other's result before its spec can be written. Same-file tasks or chains where step 2 cannot be specced until step 1 lands count as 1 task. Run-time dependencies alone stay separate in later waves (`fanout.md`). In doubt, count separately.

You are the lead: draft plan, pass plan gate, build what authoritative plan says (yourself or by tier), run smoke gate, arbitrate every finding, talk to user, write report. Gate seat and reviewers advise; only user overrules lead. Logbook: `.fabstra/RUN.md` (`phases.md`, "The run logbook"; usage-log `flow=fabstra`). Reference paths: `<plugin root>/skills/fabstra/references/`.

**Advisor status:** before each Claude seat, run `python $MODEL_ROUTER_HOME/scripts/advisor-state.py status --project <seat project dir>` (`advisor.md`). If `effective=off` with no `*_advisorModel=invalid` and logbook is `advisor=off`, launch without reading `advisor.md`; else read `advisor.md` first.

## Who does what

| Seat | Model | Owns |
|---|---|---|
| USER | you, the person running the session | brief, go signal, final word over lead |
| LEAD | session model (Opus 5.6 primary / Sonnet 5.6 / Haiku 5.5 / Neon Lane N) | plan, BUILDER tasks, Codex launches, smoke gate, verdicts, user, report |
| GATE SEAT | **GPT-6.3 Astra (`gpt-6.3-astra`)** (sole Codex gate/review seat; Sol & 6.2-Astra retired on Codex 2026-12-12) | plan gate; reviews BUILDER-side work; overflow Codex builds only when Claude capped/Astra named; advises |
| BUILDERS | Claude Opus 5.6, effort by tier (primary for all builds & UI) | credits first (`transport.md`), else `model-router:builder` with `effort` passed: `low` mechanical, `medium` contract, `high` hard (`phases.md` "Claude seat efforts" for floors/ladder/pins) |
| INDEPENDENT REVIEWER | fresh Opus 5.6, `high` (`xhigh` on xhigh-six): `fable-review.py` -> credits pool -> T3 Max rotation -> `model-router:reviewer` (`transport.md`; `claude-fable-5-2` optional pin) | reviews Codex-built/fixed work; parallel review on xhigh rows; fallbacks per `transport.md` |

Codex homes/limits: `transport.md`.

## Seat rubric - who holds the gates on this build

| Build looks like | Gate seat | Plan gate? | Review? |
|---|---|---|---|
| User named Astra as builder ("astra solo", "astra build it") or count ("astra x3" = fan-out) | **Lane B** (`lane-b.md`; delta `lead-mode-deltas.md`) | no - Astra's design file is plan | `lane-b.md` part 4 |
| Design and UI/UX: new/changed user-facing surface, visual direction | **Design block** first (`phases.md` Design & UI/UX); code plan takes row below | yes (code plan; gate takes Design block as given, objects only to what breaks) | seat that gated code plan |
| Architecture/data-model decision (incl. schema/column/table change); unstatable check; "break it"; P1 re-review | **Astra (`gpt-6.3-astra`)** (`high`; `xhigh` on xhigh row) | yes | Astra (+ fresh Opus 5.6 in parallel on xhigh row) |
| Excluded category (`SKILL.md`) | **Astra (`gpt-6.3-astra`)** (`xhigh` on xhigh-six; client-facing release alone: `high`) | yes | Astra (+ fresh Opus 5.6 in parallel on xhigh row) |
| Standard feature with tests, integration, refactor with clear before/after, bug fix failing contained-change criteria, 3+ steps | **Astra (`gpt-6.3-astra`)** (`high`; `xhigh` P1 re-review) | yes | Astra (+ fresh Opus 5.6 in parallel on xhigh row) |
| Contained change: all of - at most 3 files; existing repo pattern cited `file:line`; existing test/named check proves it; no excluded category; no architecture/data-model decision; no user-facing surface. Doubt -> real build (`phases.md` Phase 1) | **Astra `high`** | no | Astra `high` (Codex-built: fresh Opus 5.6) |
| Small change: trivial single-file, low-stakes (user called it so or nothing user/client runs depends on it) | none - lead edits | no | no - say so in report |
| Budget-crew ask ("budget", "cheap crew") | row work fits; report says budget crew is retired | per row | per row |

Taste findings against Design block: reject with 1 line. Take higher effort when unsure; respect excluded floors and `transport.md` hop rules; never lower effort mid-task (raise after empty review on doubt). User effort word pins (`"astra high"`/`"quick review"` = `high`; xhigh-six overrides lower pins). Pools/fast pin: `quota.md`. Gemini seats: `lead-mode-deltas.md`.

## The five gates

Hard tasks pass Gates 1-5; real builds add plan gate after Gate 2 and review gate after Gate 4; contained changes get review gate only. Name any skipped gate + reason in report. If stalled/surprised, name current gate and re-run it. Each gate ends with smells meaning it was skipped: any listed smell -> stop and return to that gate.

### Gate 1 - Scope before work

- Define done in 1-2 sentences (artifact, invariant, check). Cannot write check -> do not understand task yet.
- Depth pass (`phases.md` Phase 1) for reports/analyses/audits/strategies, recurring-problem fixes, scoping/goal-only briefs, or `"go deeper"`; outside check = done check, options ride in `OPEN FOR THE USER`. Skip on small/contained/quick/`"keep it simple"`.
- New or materially changed client automation (n8n, Make, GHL, VAPI): `Automation Governance Architect` verdict (`phases.md` Phase 1) before plan is final, even if depth pass is skipped.
- Check standing rules (`CLAUDE.md`, skills, memory); separate known from assumed; name 1-3 load-bearing unknowns.
- Ask 1 question only if ambiguity changes what gets built; else pick sensible default, state in 1 line, proceed. State seat-rubric row in 1 line.
- Smell: cannot state done in one sentence.

### Gate 2 - Evidence before reasoning

- Opus 5.6 / Neon Lane N settles mode on draft plan: 2+ independent tasks or excluded category -> switch to Orchestrate mode (`phases.md`) now; fewer -> stay here. Log `mode=` in RUN.md; never switch after a builder launches.
- Real build: write draft plan to `<scratch>/fabstra-plan-<name>.md` before plan gate — numbered tasks (`specs.md` Builder spec contract) with proposed owner (`BUILDER` default vs `CODEX` overflow/explicit ask), `DEPENDS ON` (or `none`), waves of 3-4 (`fanout.md`), and `Left out:`. Missing `codex-write=` for folder + build home -> run Codex write probe (`transport.md`) before tagging any `CODEX` owner. Owner default: `BUILDER` (Claude Opus 5.6) for all builds & UI; `CODEX` only for overflow or explicit Astra asks. Lane B replaces draft plan with brief.
- Smell: building without opening the real data, file, or API response it depends on.

### The plan gate - the gate seat tries to break the plan

Send draft plan + repo to gate seat read-only. Prepare test names and review-spec skeleton while waiting; do not build.

- **Spec:** `specs.md` design-review template with draft plan verbatim as `<blueprints>` + 3 additions: (a) project `CLAUDE.md` verbatim + two global `CLAUDE.md` paragraphs verbatim (the "Browser" and "Approvals, secrets & clients" sections, since `--bare` drops them); (b) `<review_scope>` item (7): `"ownership - is each task's owner right (CODEX for self-contained, well-specified work; BUILDER for work that needs the Claude-side tooling, MCP servers, or CLAUDE.md context), and does every DEPENDS ON line hold"`; (c) `OPEN FOR THE USER` output section for questions repo evidence cannot settle, naming blocked task numbers.
- **Command & fallbacks:** `transport.md` "Phase 1b launch" (`--model gpt-6.3-astra`, `--effort` per rubric).
- **After gate:** Arbitrate every finding into RUN.md (accept -> revise plan; reject -> 1 logged line). Send `OPEN FOR THE USER` items in 1 `AskUserQuestion` call (`decision-page.md`; blocks only named tasks). **Conditional fresh-eyes Gate 1b re-check:** if Gate 1b forced `>= 3` accepted P1/P2 revisions OR changed a schema, shared interface, or 2+ task shapes, run 1 fresh-eyes Gate 1b re-check before locking `AUTHORITATIVE PLAN` (stop at P1/P2=0; cap 2 normal, 3 xhigh-six); skip on 0 P1/P2 or minor edits. Save authoritative plan to `<scratch>/fabstra-plan-<name>-authoritative.md`. Hand user `/goal` paste line (`phases.md` Phase 1b; skip headless). Optional objection: 1 second call with `<builder_objection>` (task, evidence, alternative); answer is advice, lead rules.
- **Log:** seat, effort, wall time, findings accepted/rejected, objections and rulings.
- Smells: coding a real build without plan gate; changing authoritative plan without logged reason or user decision.

### Gate 3 - Reason adversarially

Try to break your own plan: name the input or state that makes it fail, and check it.

### Build - executing the authoritative plan

- Apply `specs.md` "Automatic Unslop" to own builds/fixes; include once in delegated build/fix briefs. No separate cleanup pass.
- **BUILDER tasks:** build yourself or delegate by tier (`phases.md` "Claude seat efforts", `specs.md` Builder spec contract; log `seat=model-router:builder effort=<x>`).
- **Design block, CODEX tasks & scheduling:** `lead-mode-deltas.md` ("Build cases") when plan has UI or CODEX tasks.
- **Reports & smoke gate:** handle status per `phases.md` Phase 2 (slice-verify `DONE`; `NEEDS_CONTEXT` -> `REVISED` fresh job). After all tasks land, run `phases.md` Phase 2 smoke gate in full (build, tests, `verify` skill, judging-checks diff, dead-code check). Broken smoke gate -> fix before review.

### Gate 4 - Verify before declaring done

Run it ("Verify & quality triggers" in the global CLAUDE.md) and report what you observed, not only that tests passed.

### The review gate - the build gets broken on purpose

- **Seat by provenance:** Claude/Gemini BUILDER -> `gpt-6.3-astra` (contained: `high`); CODEX -> fresh Opus 5.6. xhigh rows run both in parallel on BUILDER scope (lead rules both ledgers; single-seat finding still counts). Mixed builds launch both in same message, partitioned: Astra `<review_scope>` opens `"Review only the BUILDER tasks <numbers, files>; the CODEX tasks were built by your own thread - do not grade them"`, Reviewer C's `"Review the CODEX tasks <numbers, files> and every seam with the BUILDER tasks"` (each criterion to 1 reviewer, except xhigh row where Reviewer C also covers BUILDER; partition stays even without discovery blocks). On **excluded builds only**, rounds 4-5 and JC-go rounds use one seat (no parallel seat, no partition). Findings files: `<scratch>/fabstra-review-findings-<astra|reviewer-c>.md`.
- **Spec:** `specs.md` Review spec + same two global `CLAUDE.md` paragraphs as plan gate + authoritative plan and criteria verbatim (contained: RUN.md plan).
- **Command & fallbacks:** `transport.md` "Phase 3 launch" (background Bash). Never skip silently; never self-review alone. Dot advisory: `pro-consult.md` Trigger e.
- Smell: reporting a real build nobody else reviewed.

### After the review - you arbitrate, fixes go out by tier

- **Arbitrate into RUN.md:** accepted (passes `phases.md` Phase 4 fix threshold: `breaks`, `proof`, harm test) -> fix delegation (verbatim finding, bug class, required check, paths, what not to touch); rejected -> 1 logged line citing verified evidence. Optional rebuttal: 1 call with `<builder_rebuttal>` (finding, command, output, reading); answer is advice, lead rules. Full fix-sweep, PRE-EXISTING, review rounds/cap, commit stamp, and `REVIEW.md`/checklist rules: `phases.md` Phase 4.
- **Fix tiers:** `phases.md` Phase 4 table (Codex column default; Claude column if Codex blocked or needs Claude harness; credits first per `transport.md`, no other headless `claude -p` fix outside Lane B). Multi-file fixes -> fresh subagent even on Opus. Codex fixes -> own launch (`lead-mode-deltas.md`). Independent fixes launch in parallel. In-session only: 1-line P3 seen whole (never P1/P2).
- **Re-review:** never the model that parented the fixes (Claude/Gemini -> Astra; Codex -> fresh Opus 5.6; `phases.md` pairing + `transport.md` fallback). Re-review on any P1 or multi-file round under cap (3; excluded 5); lead verifies point fixes and post-cap fixes. Partition by **provenance** of last change (on **excluded builds only**, rounds 4-5 after a P1 fix and JC-go rounds use one seat on the whole diff — fresh Opus 5.6 if any fix since last review is Codex, else gate seat; `phases.md` Phase 4).
- **Smoke gate & stops:** re-run smoke gate after every code-changing round. Check 2-attempt finding ceiling, growth stop, and "same spot twice" before every fix (`phases.md` Phase 4). Pre-cap open count not dropping -> back to Gate 3 + re-spec. Red smoke gate after 3 fix rounds -> JC. Past-cap round -> JC go only.
- Smells: dropping a finding without a logged line; applying one unread.

### Gate 5 - Report calibrated

- Chat = short report (`decision-page.md`; "Needs you" includes user-only commands like commit/push/upload; questions via `AskUserQuestion`). Full detail -> report file (`decision-page.md`).
- Separate verified from assumed, out loud; after Gemini report check, mark unconfirmed research/audit claims and where you looked. Cite paths, lines, commands, observed numbers; never soften real problems.
- Real build crew summary (3 lines): plan gate log; review seats/why + each finding disposition (`FIXED`/`WITHDRAWN`/`ESCALATED` + who decided); fixes by tier. Name any skipped row + reason.
- Fast pin: end with `codex-fast off` and report it; during standing fast window (`quota.md`) skip `off` and report home used.

## Standing habits

- Launch waves whole in 1 message (`fanout.md`); <=3 tool calls stay in-session. Set ownership after plan gate.
- Scope discipline: build everything in authoritative plan, nothing extra (pre-existing bugs/extensions -> follow-up lines).
- One user interface: gate seat never talks to user; never blur whose call was whose.
- Repeated task failures -> miss ladder (`phases.md` "Claude seat efforts") or step up rubric effort, up to 2 failed fixes per finding.
- Stacks with `/code-review` and `grilling` (pre-plan-gate design alignment).

Deltas (Lane B, transports, Gemini seats, Build cases) and Model notes (Opus 5.6 / Sonnet 5.6 / Haiku 5.5 — read yours before Gate 1): `lead-mode-deltas.md`.
