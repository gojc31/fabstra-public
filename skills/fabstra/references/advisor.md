# Advisor - Fable consult by default, the tool on opt-in

Contents: What it is; The run's line; Fable consult on credits (default); The switch; Lifecycle; Pairing; Cost and limits; Who must not consult; What the builder does

Reached from: SKILL.md References (per seat: before each Claude seat unless `advisor-state.py status --project` prints effective=off with no `*_advisorModel=invalid` line and the logbook says `advisor=off`), the global CLAUDE.md "Hard work, reviews & consults" section (the precedence rule), specs.md "Advisor block", phases.md "The run logbook" (the `advisor=` line, parking and the report), lead-mode-deltas.md (the senior seat)

## What it is

Claude Code's advisor tool (`/advisor <model>`, setting `advisorModel`, flag
`--advisor <model>`; experimental) lets a seat's model consult an
equal-or-higher Claude model mid-task, inside that seat's own turn. Its
replies are advice under Rule 6: checked against the spec and the code, and
the lead still rules. A seat that consults it starts no orchestration flow.
It is not a review, and not Pro consult (pro-consult.md), which is the lead's
and sees only a brief.

The 2026-11-12 pilot and the superseded always-on decision:
archive/2026-12-04-advisor-history.md.

## The run's line

Every run logs one line with the plan in RUN.md (JC 2026-11-12; default
flipped to off by JC 2026-11-20):

- `advisor=off` - the default; no word about it in the brief. The Fable
  consult on credits applies (below).
- `advisor=fable` - the brief says "advisor fable".
- `advisor=opus` - the brief says "advisor opus".
- `advisor=off (no advisor)` - the brief says "no advisor": neither the tool
  nor the consult.
- `advisor=off (cli below 2.1.321)` - an opt-in run whose switch-on fell back
  (below); the consult does not replace the tool there.

A logbook with no `advisor=` line counts as `advisor=off`.
An auto run is one logged `advisor=fable` or `advisor=opus`
(opt-in only, JC 2026-11-20); an opt-out run is one logged `advisor=off`
in any form. Review and experiment seats stay advisor-free on every run (Who
must not consult).

## Fable consult on credits (default)

`scripts/fable-consult.py` asks Opus 5.6 (`--model
claude-fable-5-2` only when pinned) over the plain Messages API on the
pool's plan credits, not the subscription (JC 2026-11-20). It is a plain API
call, not Claude Code, so it works from every surface:

    python $MODEL_ROUTER_HOME/scripts/fable-consult.py (maintainer's machine only - not shipped) (--brief "<question>" | --brief-file <path>) [--transcript <jsonl> | --session-id <id> | --no-transcript] [--files <path> ...] [--effort high] [--model claude-fable-5-2] [--pool pool|client-<slug>] [--own-work] [--out <file>] [--dry-run]

Without a transcript flag it attaches this session's transcript, condensed.
The cost bound is the script's own default; pass `--max-usd` only to change
it. Every flag, the pool order and the ledger: the script's docstring.

| Exit | Meaning | What to do |
|---|---|---|
| 0 | advice | weigh it under Rule 6 |
| 2 | bad arguments or config, unknown or refused pool, no account, transcript not found, or the cost bound exceeded; nothing was sent | a client pool refused for another client's material: once more with `--pool pool`; else log it, tell JC once in that reply, carry on without it |
| 3 | refusal, max_tokens or empty | the same |
| 4 | API, network, or every allowed account out of credit | the same |

No non-zero exit ever switches the advisor tool on as a substitute.

**Which pool pays.**
- A client's work passes `--pool client-<slug>` when that client has an account
  in `~/.claude-credits/accounts.json`; a client with none uses the default
  pool (JC 2026-11-25).
- The script checks whose material goes out: the cwd, `--files` and
  `--brief-file` by path, a session-store transcript (attached ones too) by the
  working folders it records, an explicit `--transcript` from elsewhere by its path as well. With
  no `--pool` it picks a client pool only when all of that is the one client's.
  An explicit `--pool client-<slug>` is refused (exit 2, nothing sent) for
  another client's material: run it again with `--pool pool`.
- The same check holds for every client account a consult could use,
  `--own-work` and `--account` included: another client's material, a folder no
  client lists, or a transcript that records no working folder keeps client
  pools out. `fable-review.py` refuses a wrong explicit pool the same way.
- A dry pool borrows by itself: a client's work borrows only JC's own `pool`.
  JC's `pool` borrows a client pool only for JC's own work (JC 2026-11-28, "my
  work only"), and only when both locks hold: the `--own-work` flag, and the
  cwd plus every `--files`, explicit `--transcript` and `--brief-file` path
  under a root in `~/.claude-credits/own-work-roots.txt`. An explicit
  `--account <id>` obeys the same rule.
- `--own-work` is for JC's own tooling work only, never client or cross-client
  work. Such a consult keeps its `--brief-file`, `--files` and plan inputs
  under `<repo>/.fabstra/scratch/`, never in the session scratchpad.
  own-work-roots.txt never lists a Temp or scratchpad folder, the home folder,
  or a folder holding client work.
- Own work with both locks and no `--pool` or `--account` pays first from the
  pools in accounts.json `own_work_first_pools`, then `pool` (JC 2026-11-29).
- stderr names each borrowing or the lock that failed, and the footer's
  `account:` line names the pool that paid.

**Precedence** (JC 2026-11-20; the single statement of it):

1. Default (`advisor=off`): no subscription advisor tool. The consult
   checkpoints of the global CLAUDE.md "Hard work, reviews & consults" section apply to every
   top-level session, a FabStra lead included. FabStra's plan call (below)
   IS that section's "before committing to a plan" checkpoint, not an extra
   one, and like it runs only when the plan gets no Gate 1b.
2. "advisor fable" or "advisor opus" in the brief or from JC
   (`advisor=fable|opus`): the subscription tool at those checkpoints INSTEAD
   of the script, never both; the rest of this file runs it, switched on
   before the first checkpoint and off only after the last (Lifecycle). A
   default run never switches the tool on.
3. "no advisor" (`advisor=off (no advisor)`): neither.

- **The lead's plan call.** Skip it when the lead already runs the consult's
  model (an Opus 5.6 lead without a `--model` pin) and log
  `consult-plan=skipped (same model)`: Gate 1b and the Gemini consult give the
  outside view (JC 2026-12-22). Any other lead on a default run whose plan gets no Gate 1b (contained or small change, Lead mode without a
  gate) makes its one plan call (Lifecycle: after the plan and task split,
  before the build) as `fable-consult.py --brief "<the plan question>" --files
  <scratch>/fabstra-plan-<name>.md` (plus `--pool client-<slug>` or `--own-work`, as above)
  with the session transcript, and logs
  `consult-plan=yes` (a failed call: `consult-plan=failed (exit <n>)`). A
  plan that gets Gate 1b logs `consult-plan=skipped (gate 1b)`. A consult JC
  asks for always runs.
- **Builders.** A builder may call `fable-consult.py --no-transcript --files
  <the files it is deciding on> --brief "..."` at most twice - before
  settling the approach and before DONE - as the builder spec's consult block
  says (specs.md, "Advisor block"); the lead logs the count as `consults=<n>`.
- **Never.** Review, gate and grading seats never consult (Who must not
  consult).

## The switch

`python $MODEL_ROUTER_HOME/scripts/advisor-state.py` with `status
--project <dir>`, `on <fable|opus>` or `off`. Spell it with exactly that
prefix: JC's allow rule is `Bash(python
$MODEL_ROUTER_HOME/scripts/advisor-state.py *)`, and any other
spelling meets a permission prompt. `on` and `off` write `advisorModel` in
the user settings file (`~/.claude/settings.json`) only, keeping every other
byte; they cannot set or clear the project's `.claude/settings.json` or
`.claude/settings.local.json`. Exit codes: 0 ok, 1 backup not written
(nothing written), 2 bad model, 3 Fable refused below CLI 2.1.321, 4 settings
unreadable or invalid (nothing written), 5 write not confirmed (file left as
it is, backup named), 6 settings changed by another writer (nothing written).

Every status read in this file is
`python $MODEL_ROUTER_HOME/scripts/advisor-state.py status --project <the seat's project dir>`.
The effective state is that output's `effective=` line (local beats project
beats user, and `CLAUDE_CODE_DISABLE_ADVISOR_TOOL` set to a true value in the
lead's environment or a settings `env` block makes it `off`). A bare `status`
reads the user file only and never counts as a state check. Any
`*_advisorModel=invalid` line blocks: the lead records the status output in
RUN.md and asks JC.

`/advisor <model>` and `/advisor off` stay JC's manual override: they write
the same user setting, and the run reads whatever is effective at its next
status read.

## Lifecycle

An Opus 5.6 orchestrator or lead on an auto run makes one advisor call per
plan (a default run follows "The lead's plan call", above): after drafting the plan and task split, before the plan goes to the
gate seat (JC 2026-11-16). It weighs the reply under Rule 6 and logs
`advisor-plan=yes` in RUN.md. A Fable orchestrator skips it, since a Fable 5.2
advisor adds nothing to a Fable 5.2 lead. Past that call the lead consults
only at the global checkpoints (Precedence above); the lead session holds it
while it is on. Only auto runs switch. An opt-out run never runs
`on` or `off` - not at a mismatch, not when it stops early, not when it
parks: the shared setting may belong to another live run.

An auto run logs two more lines beside its `advisor=` line and keeps them
current: `advisor-wrote=yes|no` (whether this run wrote the setting that is
on now) and `advisor-phase=build|post-build`. Only a run logged
`advisor-wrote=yes` ever runs `off`, and only after the ownership re-check
(Switch off): the flag is re-checked, not remembered.

**Fable CLI check** - every branch that would confirm or adopt `fable` (the
already-equal fast path, the confirm after `on`, and the build-phase launch
and re-assert below) also requires `fable_ok=yes` in the same status output.
`fable_ok=no` or `fable_ok=unknown` takes the exit-3 path below: the run goes
advisor-free, logs `advisor=off (cli below 2.1.321)`, writes nothing, does
not clear an existing setting, never sends the builder paragraph, tells JC
once, and is an opt-out run from then on (no `on`, no `off`).

**Switch on** - an auto run switches on before its first checkpoint: before
the lead's plan call (after drafting the plan, before the gate; a Fable lead,
which makes no plan call: before its first Claude seat). It starts with the
status read and writes nothing before it:

- `user_advisorModel=unset`, no project or local override, the disable
  variable unset in both places and no `invalid` scope: `on <model>`, then
  the status read again (exits below).
- `user_advisorModel` already equal to the run's model, `effective=<the run's
  model>`, `fable_ok=yes` when that model is `fable`, and no other blocker:
  write nothing; on is confirmed; log `advisor-wrote=no`.
- Another model in the user file, a project or local override, the disable
  variable set to a true value, or any `invalid` scope: write nothing, log
  `advisor-wrote=no`, stop and ask JC.

The run logs `advisor-phase=build` once on is confirmed. After `on`:

- Exit 0, no `invalid` scope, `effective=<the run's model>` and
  `fable_ok=yes` when that model is `fable`: on; log `advisor-wrote=yes`.
- Exit 0 but `effective` differs from the run's model: log
  `advisor-wrote=yes`, stop and ask JC - never declared matched.
- Exit 3: nothing written; the run continues advisor-free, logs
  `advisor=off (cli below 2.1.321)` and `advisor-wrote=no`, tells JC once,
  and is an opt-out run from then on.
- Exit 6: the status read, then this switch-on path once more; a second 6
  logs `advisor-wrote=no` and goes to JC.
- Exit 5: the status read, compare `advisorModel` with the named backup,
  stop and ask JC; log `advisor-wrote=yes` only once JC confirms the file
  holds this run's write, else `advisor-wrote=no`.
- Exit 1, 2 or 4, or a permission denial: nothing written; log
  `advisor-wrote=no`, stop and ask JC (a denial means the allow rule above is
  missing or the script's path changed).

**Before each Claude seat** - every run re-reads the effective state with the
status read before each Claude seat it launches, not only the first: consults
are model-driven, the setting is shared by every session in every folder, and
another run or JC may have changed it since the last seat.

- Auto run in the build phase, before a builder seat:
  - effective state matches its line (with `fable_ok=yes` on a `fable`
    run; otherwise the Fable CLI check above): launch;
  - effective state `off` with `user_advisorModel=unset` and no other
    blocker (another run switched it off): re-assert through the switch-on
    path above (`on <model>` and the status read again); a write there logs
    `advisor-wrote=yes`;
  - any other mismatch (another model in the user file, a project or local
    override, the disable variable set to a true value): stop and ask JC.
    The lead never overwrites another run's model and never unsets the
    disable variable silently.
- Auto run, before a seat that is not a builder (reviewers, gates, graders),
  and before any seat in the post-build phase: the status read only, never
  `on`. The spec carries the do-not-consult line on every run.
- A post-build fix round that needs a builder again re-enters the build
  phase through the switch-on path (log `advisor-phase=build`); it switches
  off only as Switch off says (below).
- Opt-out run, an advisor effective: stop before that launch and ask JC. It
  must not switch off a setting another live run may need.
- Headless `claude -p` Claude seats always carry an explicit state:
  `--advisor <model>` on an auto run, only after that launch's status read
  found the disable variable unset; `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1` in
  the child's env on an opt-out run, as the pilot's control arm did (references/archive/2026-12-03-lane-d.md).

The builder paragraph (specs.md "Advisor block") goes into a builder spec only
when the effective state matches the run's line; otherwise the lead asks JC
before launching and never sends the paragraph to a seat without an advisor.
Review, gate and grading seats get the do-not-consult line (below) on every
run.

**Switch off** - an auto run logged `advisor-wrote=yes` runs `off`, then the
status read:

- after its last builder has landed (after the final accepted fix round)
  and any pre-done checkpoint global CLAUDE.md still asks for has run (none
  on a run with Phase 3 + smoke gate, unless a question stays open), before the
  report; once cleanup is confirmed it logs
  `advisor-phase=post-build`;
- whenever it parks (logbook `parked`, `/clear-prep`) or stops early.

Before every `off` the lead re-checks ownership with the status read: it runs
`off` only when `advisor-wrote=yes` and `user_advisorModel`
equals the run's model. If the user setting is now a different model or
already unset, someone else changed it (JC's `/advisor`, another run): do not run `off`, set
`advisor-wrote=no`, log what the status read showed, and tell JC in one line.
No question is needed, unless an advisor is still effective after the run's
last builder - then the ask-JC rule of the shutdown policy below applies.

A run that never wrote the setting (`advisor-wrote=no`: blocked at switch-on,
already equal, exit 3, an opt-out run) never runs `off`; it logs
`advisor-phase=post-build` once its last builder has landed. Other live auto
runs re-assert at their next builder seat, so `off` never needs to know about
them. Shutdown policy, for every `off` that does run:

- Exit 0, and the status read shows no `*_advisorModel=invalid`,
  `user_advisorModel=unset` and `effective=off`: cleanup confirmed; log it in
  RUN.md and set `advisor-wrote=no` (nothing left to clean).
- Exit 6: the status read, then `off` once more.
- Exit 5, 1 or 4, a second 6, any `invalid` scope, or an advisor still
  effective after `off` (a project or local override that `off` cannot
  clear): cleanup is not logged as done; the lead records the status output
  in RUN.md and asks JC.

## Pairing

The advisor must rank at or above the seat's model (equal is allowed): Opus
5.6 seats take an Opus or Fable advisor; a Fable 5.2 session accepts only a
Fable 5.2 advisor, so an Opus advisor never attaches to a Fable orchestrator
or Reviewer C. An invalid pair in `-p` mode prints a warning and runs without
it. Fable 5.2 as advisor needs CLI 2.1.321+ (the switch refuses it below,
exit 3).

## Cost and limits

No call cap. Each consult re-reads the whole transcript uncached at the
advisor's rate (about 55k input tokens on a fresh headless seat), and the
seat's stream pauses while it runs. The Fable advisor spends JC's Fable
allowance on every consult - about $1.78 per medium build in the pilot. While
it is on, every new Claude session in every folder gets it too, not only this
run's seats; the switch-off steps above end that.

## Who must not consult

Review seats (Reviewer A/B/C, the design gate, the gate's re-check calls),
blind graders, and experiment and trial seats. On every run, their specs carry
this line, verbatim:

"Do not consult the advisor tool or fable-consult.py in this session; this seat's judgment must be its own."

The orchestrator consults only at the global checkpoints (Precedence), its
plan call (Lifecycle) being one.

A Haiku lead asks it first on a judgment call (lead-mode-deltas.md, the
senior seat).

## What the builder does

Only when the effective state matches the run's line (Lifecycle), its spec
carries the advisor block (specs.md), verbatim:

> An advisor model is attached to this session. Consult it before you settle how to build the feature, and again before you report DONE; it reads your whole transcript, so ask in one line. Its reply is advice: check it against this spec and the code before you act on it. In your report, list each consult and what you did with its advice.

The builder lists each consult and what it did with the advice in its report;
the lead logs the count on the task line (`consults=<n>`). On a default run the
builder spec carries the consult block instead (specs.md, "Advisor block").
