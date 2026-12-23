# advisor.md history

Moved word for word out of advisor.md on 2026-12-04. The fable-consult text is the long form of that script's docstring; the script rules where they differ.

## Evidence

Pilot 2026-11-12 (`~/.fabstra/RUN-advisor.md`): headless Opus 5.5 builders at
medium effort, tasks B/D/E of the ownership-test harness, n=9 runs per arm,
under these specs:

| Arm | All hidden tests passing | Median cost per run | Median wall |
|---|---|---|---|
| No advisor | 6/9 | $0.48 | 79 s |
| Opus 5.5 advisor | 6/9 | $1.31 | 176 s |
| Fable 5.2 advisor | 7/9 (one task-E run caught the header-row rule) | $2.61 (Fable advisor share $1.78) | 262 s |

Every advisor run consulted twice. The blind grade found no behaviour changes
in any arm. Under the bar set before the pilot (2 or more additional passing
runs) neither advisor showed a measured gain.

Decision (JC, 2026-11-12, superseded 2026-11-20): the advisor ran
automatically on every run with Fable 5.2 - JC's choice, not a recommendation
the data made. Since 2026-11-20 the tool is opt-in and the Fable consult on
credits takes its place (The run's line).

## Fable consult: command, exits and pool order

`scripts/fable-consult.py` asks Fable 5.2 over the plain Messages API on the
pool's plan credits, not the subscription (JC 2026-11-20). It is a plain API
call, not Claude Code, so it works from VS Code too. Command shape:
`python $MODEL_ROUTER_HOME/scripts/fable-consult.py (maintainer's machine only - not shipped) (--brief "<question>" | --brief-file <path>) [--transcript <jsonl> | --session-id <id> | --no-transcript] [--files <path> ...] [--effort high] [--max-usd 2] [--pool pool|client-<slug>] [--own-work] [--out <file>] [--dry-run]`.
By default it attaches this session's transcript (condensed: tool results
trimmed to 2k/8k, thinking dropped). Exit 0 advice; 2 bad arguments or config, no
account, transcript not found, or a pre-flight bound over `--max-usd`
(nothing sent); 3 refusal, max_tokens or empty; 4 API, network, or every
account of every allowed pool tried out of credit (`no allowed pool has usable
credit (client pools not borrowed: <why>)` when client pools were left out). Ledger rows are `"kind": "consult"` in fable-review's
ledger. A client's work bills `--pool client-<slug>` when that client has an
account in accounts.json; a client with none uses the default pool (JC 2026-11-25).
With no `--pool` and no `--account`, accounts.json `pool_roots` asks the client
pool whose folders hold every content input, else `pool` (JC 2026-11-29); the
attached transcript is one of them, so this routes only with `--no-transcript` or
a `--transcript` file under that client's roots.
The asked pool goes first; when it has no usable account, or every account of it
answers credit-low, the script borrows JC's own `pool` (a client's asked pool
borrows nothing else, whatever the locks), and under the asked `pool` a client
pool only for JC's own work (JC 2026-11-28, "my work only"): `--own-work` - only for JC's
own tooling work, never client or cross-client work - plus the cwd, every
`--files` path, an explicit `--transcript` and `--brief-file` under a root in
`~/.claude-credits/own-work-roots.txt` (the auto-found session transcript and
the inline `--brief` are covered by the flag). An `--own-work` consult keeps
its `--brief-file`, `--files` and plan inputs under `<repo>/.fabstra/scratch/`
(inside the own-work root; `.fabstra/` is git-ignored in fabstra, model-router
is not a git repo), never in the session scratchpad; own-work-roots.txt never
lists a Temp or scratchpad folder, the home folder, or a folder holding client
work. `pool` goes first, then client
pools by most estimated credit left, with one stderr borrowing line (for
that own work with no `--pool` and no `--account`, accounts.json
`own_work_first_pools` go before `pool`, JC 2026-11-29); without
both locks one stderr line names the lock that failed. An unknown pool name is
exit 2, never a borrow, even with `--account`; an explicit `--account <id>`
bypasses the pool order and obeys the same rule (a client's work: an account
of its pool or `pool`; under `pool`, a client account needs both locks). The footer's
`account:` line and the ledger row name the pool that paid, with
`(borrowed; asked pool <X>)` / `asked_pool` when borrowed; the full rule is in
transport.md, "Reviewer C on credits (fable-review.py)", Command.

## CLI probe

An invalid pair in `-p` mode prints a warning and runs without
it (local probe, CLI 2.1.318; the docs say it exits at launch). Fable 5.2 as
advisor needs CLI 2.1.321+ (the switch refuses it below, exit 3); check
the installed CLI.
