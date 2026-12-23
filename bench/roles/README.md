# bench/roles - who should plan, build and review?

Compares models by role. Each run is one agent in its own folder with one job; scoring is mechanical, with no model as judge.

Tasks: 1 = `brief.md` (a billing engine). 2 = `q/brief.md` in `q/base` (a crash-safe job queue; labels start with `q-`).

1. `python oracle/validate.py`, `python q/oracle/validate.py`, `python q/oracle/masking.py [--pairs]`: prove the oracle first. All must end in OK.
2. `python make.py <kind> <label> [source]` makes a work folder outside the repo (`ROLES_WORK`, default the temp folder) and prints the prompt path. Kinds: `solo`, `plan`, `build <plan label>`, `review <bug set or build label>`, `fix <review label>`.
3. Start a T3 delegate titled `roles eval <folder name>` with the task "Read <prompt path> and do exactly the job it describes."
4. `python collect.py` scores what has finished. `PEEK` marks a run that opened the oracle: discard it.

Scoring: a build is run against hidden tests plus 300 seeded scenarios (task 1) or 1,500 crash and interleaving schedules (task 2; it runs in both list orders, `q/oracle/order.py`). A review finding counts when its test passes on the reference and fails on a copy with one planted bug.

Traps found on the way:
- Read every `wrong` finding by hand. All of them so far were real gaps in the references: `--at` with a malformed instant (task 1), and an `enqueue` paused while others add jobs (task 2). Both references still have them.
- Set C: C1 and C2 cannot be seen when C10 and C5 are present, so 8 of 10 is a full score. Set D was built with `masking.py` so that no bug hides another. Check new sets the same way.
- Tests run in a throwaway copy of the target, because a findings file may put its own repo first on `sys.path`.
- `KV.list` follows Python's hash seed, so one run saw one random group order and some bugs were caught only half the time. The scorer now fixes the order and checks both. All queue runs were scored again this way, with set D's own tests added for builds: no result changed.

## Readout 2026-12-22

Builds, minutes per run (plan + build). All 22 passed everything.

| Setup (effort high unless noted) | Task 1 | Task 2 |
|---|---|---|
| Opus 5.6 alone | 3.0, 2.9 | 5.5, 4.1 |
| Opus 5.6 alone, medium | - | 4.1, 4.3 |
| Opus 5.6 alone, low | 2.2, 2.5 | 3.3, 11.0 |
| Gemini 4 Neon alone | 7.6, 6.4 | 10.0, 8.8 |
| Opus plans, Opus builds | 5.8 | 13.2 |
| Opus plans, Neon builds | 7.5 | 13.3 |
| Neon plans, Opus builds | 7.8 | 14.1 |
| Neon plans, Neon builds | 9.1 | 13.0 |

Reviews, minutes per run. Every review found every provable bug.

| Reviewer | Sets A, B (task 1) | Set C (task 2) | Set D (task 2, subtle) |
|---|---|---|---|
| Opus 5.6 | 1.9, 1.8 | 2.7, 2.0 | 5.2, 2.6 (medium 2.0, low 1.8) |
| Gemini 4 Neon | 5.5, 5.7 | 8.8, 7.3 | 7.7, 8.1 |
| Fable 5.2 | 6.8, 5.5 | 9.4, 18.9 | 17.5, 11.1 |

1. Quality tied, so the tasks separate these models on time only. A separate plan added time and no quality.
2. Only Opus proved the reference gaps: `--at` in 2 of 2 task 1 reviews, the paused `enqueue` in 5 of 6 task 2 reviews.
3. Limits: 1-2 runs per cell, complete briefs, small repos, no token counts, and planted bugs rather than a model's own. An Opus session wrote the tasks, the references and the bugs, which may favour Opus.
