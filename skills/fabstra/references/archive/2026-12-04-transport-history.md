# transport.md history (moved 2026-12-04, word for word)

Nothing here is a rule; the live text is ../transport.md, ../api-seat.md and ../credits-seat.md.

## Model pins: probes, prices, CLI builds, GPT-6.1

- **Native homes run 6.2.** The 2026-11-22 re-probe passed on `.codex-pro` and `.codex-biz`, and on 2026-12-03 `codex exec -s read-only` answered PROBE-OK on `.codex-biz` and `~/.codex` for both `gpt-6.2-sol` and `gpt-6.2-astra` (4/4); every home's `sol` agent file pins `gpt-6.2-sol`. Native Codex takes each model's window from its catalogue (Sol 500000, Astra 272000), so no context variable rides a Codex launch. OpenAI: "Use GPT-6.2 Astra for the most demanding tasks or GPT-6.2 Sol for complex work at lower cost." API price per 1M: Astra $8 in / $40 out, Sol $2 / $10; both 1.05M context, 128k output. A model-rejected native 6.2 launch still hops by the hop rules below.

- **Speed.** The Codex catalogue advertises the fast (`priority`) tier for both 6.2 ids, so the fast pin and the standing fast window speed Sol and Astra on a native home. Native Codex launches need Codex CLI 0.159.2 or later: the desktop app's bundled 0.158.0-alpha.2.1 rejects 6.1 Sol, so `%LOCALAPPDATA%\OpenAI\Codex\bin\npm-0.159.2\` holds the npm 0.159.2 binaries and the `codex` shim picks it as the newest folder; delete that folder to roll back.

History. **GPT-6.1 Sol (2026-09-30).** Every Sol seat ran `gpt-6.1-sol` (released 2026-09-29; same price as GPT-6 Sol, cached input half). Since 2026-10-13 the model list advertised the fast tier for `gpt-6.1-sol` ("2x speed, increased usage"), and a native fast home sent `tier=priority` for Sol exactly as for Astra (verified by trace on `.codex-pro`). GPT-6.2 Astra and Sol entered OpenAI's Codex catalogue on 2026-11-17. Router-era context pins and effort checks: Old patterns, at the end.

## Benches and tests behind the routes

Benchmarked 2026-09-04 on the 5-bug fixture with the Sol of that day, xhigh, n=3: the Codex transport found 5/5 with zero false positives in 195-337 s.

JC 2026-11-01 restored this after the 2026-10-17 retirement: gates and
reviews always run fast on the native homes, accepting the 2.5x drain on
primary Pro. Which home a review gets: quota.md, "The fast pin".

   Why one call: the Codex child inherits the launching shell's Windows job
   object (verified 2026-09-04: `IsProcessInJob` true for a `--background`
   child), so it must be launched from a shell the harness keeps alive across
   turns - a background Bash call - not from a foreground call that a user
   message can kill.
2. **Fetch** - `node "$C" result <job-id>` from the same cwd (jobs are listed per
   workspace) and read the report from stdout. Verified 2026-09-05 with
   `--model gpt-6-astra`: launched, waited, fetched in 10 s.

Codex builds write through the Codex sandbox, which is blocked in some
folders (client-F and a client dashboard project hit EPERM on 2026-09-24; client-A
built and fixed through it the same week).

Bench 2026-11-17 (hard reviewer fixture, adapted spec, effort high): recall 8/8, 0 false positives, 0 decoy hits, 2 turns, $0.22 - the same as the Agent seat at high. It is a plain API call, not Claude Code, so it runs from any session, VS Code included (support article 17154008 covers Claude Code runs only; measured on acct1 2026-11-17).

- **Cost:** measured 2026-11-17 at effort high: $0.22 on the hard fixture, $2.68 on a 19-file docs commit; `--max-usd` defaults to $6 (JC). It is checked after each turn, so a run can end one turn above it (a $3 cap finished at $3.06; a final turn can add more); the tools stop and ask for the report at 70%. Strict pre-turn enforcement is a script follow-up.

## API seat: effort and model decisions

JC 2026-11-18: the seat serves GPT-6.2 Sol and GPT-6.2 Astra (Astra is allowed on the API seat from 2026-11-18, overriding the 2026-11-17 Sol-only rule), with GPT-6.1 Sol as the fallback; Astra costs about 4x Sol per token (Artificial Analysis $8/$40 vs $2/$10 per 1M, unverified against OpenAI's pricing page) and runs on the same go as Sol.

- **Effort reaches OpenAI only through the model id.** 8319 exposes `<model>-<effort>` ids (model `gpt-6.2-sol`, `gpt-6.2-astra`, `gpt-6.1-sol`; effort `low`, `medium`, `high`, `xhigh`, `max`), each with a proxy payload rule that sets `reasoning.effort`; CLIProxyAPI 7.3.12 drops `--effort` on this path (verified 2026-11-18: no `reasoning` field upstream, OpenAI default medium), so every API-seat call before 2026-11-18 ran at medium whatever RUN.md logged. A plain 6.2 id fails with "unknown provider"; plain `gpt-6.1-sol` is the one deprecated exception (legacy note at the end of this bullet). `--effort` is still passed (it sets Claude Code's own budget) and must equal the suffix. Legacy note: the plain `gpt-6.1-sol` id still answers on 8319 (no effort rule, OpenAI default medium) only so older sessions keep working; new launches never use it.

## Credits pool: context prefix and entrypoint

`pool/claude-*` ids are unknown to Claude Code, so since 2.1.323 they would get the 1M default (2.1.325's `CLAUDE_CODE_MAX_CONTEXT_TOKENS` fix covers only ids that start with `claude-`); the prefix keeps this seat at 200k, as before 2.1.323 (JC 2026-11-15).

Credits do not cover runs started from an IDE extension, the desktop app or the GitHub Action, even with `claude -p` (https://support.claude.com/en/articles/17154008; verified live 2026-10-09: a `claude -p` child launched from a VS Code session got upstream 400 "Credit balance is too low", $0 spent, while direct Messages API calls through the same pool returned 200).

## Old patterns

- Pre-2026-12-03 (JC 2026-12-03: FabStra seats left the CLIProxyAPI router on 127.0.0.1:8317): Sol and Astra also rode the router - proxy `claude -p` design-gate and review commands with context pins (Sol 500000, Astra 272000), Codex builds rotating over six proxy logins under `proxy-pin both`, a "proxy down" fallback row, and Lane D routed leads. The full text is in `.fabstra/backup-2026-12-03-nocliproxy/` and the `transport.md.bak-*` files.
