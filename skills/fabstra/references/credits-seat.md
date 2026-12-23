# Claude on credits seat (pool) - pins, launch details, setup

Reached from: transport.md, "Claude on credits seat (pool)", which holds the launch command, when the seat runs first, whose credits pay and the fallback. This file holds the rest.

**What the credits cover.** The Max/Team plans grant monthly Claude API credits into a linked Console org (JC 2026-10-09), and the pool proxy on 127.0.0.1:8318 serves Claude models from those orgs' API keys. Credits cover the API, Batches, Managed Agents, and Agent SDK / `claude -p` run yourself with a linked org's key. They do not cover interactive Claude Code (terminal, IDE, desktop, web) or runs started by the GitHub Action, an IDE extension or the desktop app, even with `claude -p`. So this seat is headless only, and it works only when the session that launches it is a plain terminal or a scheduled task. Elsewhere the child gets a 400 "Credit balance is too low" and `scripts/credits-run.py` refuses with exit 3: builds take the subscription Agent seats, and a Fable seat goes on to step 3 of its attempt order. Never strip or fake the entrypoint.

**Pins.** A pinned seat keeps its pin (phases.md, "Claude seat efforts", Pins):
- a Sonnet pin -> `--tier sonnet` (high); "sonnet max" -> `--tier sonnet-max`
- a Haiku pin -> `--tier haiku` (high)
- a pinned effort -> `--tier opus-low`, `opus-medium`, `opus-high` or `opus` (xhigh); Opus at max -> the raw command below
- a pin the pool cannot serve -> the pinned Agent seat

The design gate and the reviewers stay on their normal seats and on "Reviewer fallback"; every fresh-Opus seat follows "Reviewer C on credits (fable-review.py)" (both transport.md).

**Raw command.** Only for what `credits-run.py` has no tier for: an Opus pin at max (build form) and a fresh-Opus seat (review form; transport.md, "Reviewer C on credits (fable-review.py)", step 2). First `credits-pool.py status` must exit 0 and print the prefix's `usable` line.

```bash
KEY=$(proxy-key) || exit 1; CLAUDE_CODE_DISABLE_1M_CONTEXT=1 ANTHROPIC_BASE_URL=http://127.0.0.1:8318 ANTHROPIC_AUTH_TOKEN="$KEY" timeout 1500 claude -p --model pool/claude-opus-5-6 --settings '{"env":{"ANTHROPIC_DEFAULT_HAIKU_MODEL":"pool/claude-haiku-5-5"}}' --effort max --bare --append-system-prompt-file "$MODEL_ROUTER_HOME/skills/fabstra/references/verify-rule.md" --permission-mode acceptEdits --max-turns 60 --output-format json < <scratch>/fabstra-build-<name>.md > <scratch>/fabstra-build-<name>.md.out 2>&1
```

Review form (`--effort` high or xhigh, by the Reviewer C row):

```bash
KEY=$(proxy-key) || exit 1; CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1 CLAUDE_CODE_DISABLE_1M_CONTEXT=1 ANTHROPIC_BASE_URL=http://127.0.0.1:8318 ANTHROPIC_AUTH_TOKEN="$KEY" timeout 1500 claude -p --model pool/claude-opus-5-6 --settings '{"env":{"ANTHROPIC_DEFAULT_HAIKU_MODEL":"pool/claude-haiku-5-5"}}' --effort high --bare --tools "Read,Grep,Glob" --allowedTools "Read,Grep,Glob" --max-turns 60 --output-format json < <scratch>/fabstra-review-<name>.md > <scratch>/fabstra-review-<name>.md.out 2>&1
```

- The review form is read-only, with no Bash: paste the diff, or the plan and blueprints for a gate, into its spec or name the file for Read.
- Advisor state: the review form always runs with it off, as above; a build form carries the state advisor.md names for headless seats.
- A client's work replaces `pool/` with `client-<slug>/` in BOTH `--model` and the haiku mapping, never mixing prefixes; a build whose client pool is not usable runs with `pool/` in both when that line is usable, never with another client's prefix. The haiku mapping rides `--settings`, so Claude Code's small background calls go to the same pool.
- `--bare` skips CLAUDE.md, so `--append-system-prompt-file` carries the global "Verify by running" rule (verify-rule.md) into the seat.
- `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` keeps the seat at 200k (JC 2026-11-15).
- The spec goes in on stdin (`< spec.md`) with `--output-format json`; without both, the nested `claude -p` can hang after it prints.

**Setup.**
- Every linked org is credits-only: no purchased credits, auto-reload off, no invoicing. Only then does the org stop at zero. The tracker estimates what is left (grant minus cost-report spend), the cost data lags and the pool syncs every 15 minutes, so spend can overshoot the $5 floor; on a credits-only org the overshoot only fails requests.
- Accounts: `~/.claude-credits/accounts.json` (example: `scripts/credits-accounts.example.json`). An account may give only its API key; it is then untracked, and its balance is on the Console dashboard. Keys: `~/.claude-credits/secrets.env`. Balances: `bcost`.
- `python scripts/credits-pool.py sync` starts the pool proxy if it is down and probes every candidate account, tracked or not, with a tiny Haiku call; `scripts/register-credits-pool.ps1` runs it every 15 minutes and at logon. `status` runs the same probe (a non-zero exit: the proxy is down or not ours, or the skip list is unreadable). `stop` stops the proxy.
- `credits-pool.py skip <id>` only to rest a key for another reason, never after a credit-balance 400: every sync probes again, so a late grant is used as soon as it lands.
