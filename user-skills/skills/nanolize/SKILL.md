---
name: nanolize
description: Run NVlabs nanolize (clean-room codebase shrinking with frozen behavioral checks and deterministic verification) via WSL + bwrap on this PC. Opt-in only for bloated own repos or vendored OSS tools where a multi-hour rewrite justifies 35-60% ongoing token savings; use `harden` (`prune`, `bug-tests`, `invariants`, `lock`) for routine maintenance.
---

# Nanolize (WSL Non-Root Runtime + MCP)

`nanolize` (NVlabs, v1.0) rewrites a Git repository or selected capability graph from scratch in an isolated branch/worktree using four firewalled roles (Controller, Author, Test Designer, deterministic Verifier).

On Windows, native Python fails (`signal.SIGKILL` missing), so `nanolize` runs inside **WSL Ubuntu** as a non-root WSL user (`/opt/nanolize/venv`) with real Linux `bwrap` sandboxing and Linux agent CLIs (`/usr/local/bin/claude`, `/usr/local/bin/codex`).

## When to use `nanolize` vs `harden`

- **Use `harden` first** for routine dead-code reports (`harden prune`), property tests (`harden bug-tests`), invariant counterexamples (`harden invariants`), or golden-path locks (`harden lock`) — runs in minutes.
- **Use `nanolize`** only when the user asks to shrink a bloated repo or extract a lean subset of an OSS library and a multi-hour rewrite (4–48h, high token spend) is worth the ongoing token reduction.

## Wiring on this PC

- **Launcher:** `/usr/local/bin/nanolize-wsl` (source: `$HOME/bin/nanolize-wsl.sh`) automatically syncs:
  - Claude credentials from `CLAUDE_CONFIG_DIR` (default `/mnt/c/Users/<you>/.claude`) → ext4 `/home/<wsl-user>/.claude/.credentials.json` (`0600`)
  - Active Codex seat (lowest `usedPercent` from `$HOME/.t3/caches/codex*.json`) → ext4 `/home/<wsl-user>/.codex/{auth.json,config.toml}` (`0600`)
- **T3 Code MCP (your default project):** server `nanolize` runs `wsl.exe -u <wsl-user> -e /usr/local/bin/nanolize-wsl serve`.
- **CLI (PowerShell / Git Bash):** `nanolize <subcommand> ...` via `$HOME/bin/nanolize.cmd`.
- **Paths:** always pass **WSL Linux paths** (`/mnt/c/Users/<you>/...`, `/mnt/d/...`) to `nanolize` CLI and MCP tools.
- **Upstream full playbooks (read only when starting a full rewrite):**
  - `/opt/nanolize/repo/skills/nanolize/SKILL.md`
  - `/opt/nanolize/repo/skills/nanolize-run/SKILL.md`
  - `/opt/nanolize/repo/skills/simplify-code/SKILL.md`

## Quick recipes

```powershell
# Static readiness check (read-only)
nanolize doctor /mnt/c/Users/<you>/<repo> --json

# Read-only complexity & bloat inspection
nanolize inspect /mnt/c/Users/<you>/<repo> --json

# Count source tokens before/after
nanolize count-tokens /mnt/c/Users/<you>/<repo>

# Stop all running nanolize jobs, dashboards, and review services
nanolize stop
```

## Hard rules

1. **Opt-in only:** never start a `nanolize` rewrite job without the user's explicit go (runs take 4–48h and consume significant agent tokens).
2. **Clean checkout required:** target must be a Git repo with no uncommitted changes; never stash, reset, or commit on the user's branch to satisfy it.
3. **Never auto-merge:** `nanolize` writes its output to a separate result branch and sibling `nanolize-runs/<repo>/` workspace; always review the report and get JC's go before merging.
4. **Client folder placement:** default to non-client own repos (your own workspace). If the user ever approves a client test run, keep worktrees/runs inside that client's root scratch folder (never directly under `$HOME`).
5. **Runner preference:** prefer `agent=claude` (verified end-to-end with `runner-trial`: `ok: true` inside `bwrap`), or `agent=codex` when a Codex seat has quota headroom.
