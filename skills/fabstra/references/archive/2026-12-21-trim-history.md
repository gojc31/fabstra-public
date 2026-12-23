# FabStra Trim Archive (2026-12-21)

Archived retired clauses and reinstall trivia removed during Wave 3 reference compression to keep live reference files lean without losing historical records.

## Retired Codex Sol-parent clauses (formerly in `specs.md`)

Sol (`gpt-6.2-sol`, `gpt-6.1-sol`) was retired on native Codex homes on 2026-12-12 (`gpt-6.3-astra` is the sole Codex gate/build/review model; `gpt-6.2-sol` remains only on the `pro-review` ChatGPT Web bridge). Preserved for historical runs:

- **Sol-parent clause:** "You are the parent thread. Do multi-file and design-level sub-tasks yourself; spawn `terra` for a self-contained sub-task with a written contract and `spark` for mechanical steps (`luna` if `spark` is not defined in your home); never spawn `sol`. Use subagents as needed for parts that can move independently, at most 6 at once. You own the plan as written, the integration, and the single final report; pass each sub-agent its slice of the blueprint and the stack rules verbatim and the same DONE / DONE_WITH_CONCERNS / NEEDS_CONTEXT / BLOCKED protocol; never delegate your own verification. Sub-agents you spawn never spawn agents of their own. This machine is shared: consider how many builds or tests run at once and leave CPU and memory for other work; at wrap-up, stop the background jobs you started and remove the temporary files you created. The blueprint fixes the interface, the file set, and the acceptance criteria: keep those. Inside them, resolve implementation details yourself rather than stopping, and list each decision in your report. Return NEEDS_CONTEXT only when the blueprint contradicts the repository or would require changing an interface or a file the spec did not name. You are done when every acceptance criterion passes and the integration works - not at a first implementation."
- **Sol-unavailable line:** "Sol is unavailable this run: do hard-tier sub-tasks yourself; spawn only `terra` / `spark` (`luna` if `spark` is not defined); never spawn `sol`."

## Fresh-machine `astrapro` / Codex Web GPT launcher reinstall notes (formerly in `pro-consult.md`)

- Launcher 6.2.2 (6.2.0+ adds GPT-6.2 Sol; 6.1.16+ fixes the ChatGPT model-control picker) from `github.com/miuuyy/codex-chatgpt-web` (verify sha256 against `checksums.txt`), installed under `%LOCALAPPDATA%\Programs\Codex Web GPT`.
- Setup in browser-only mode: `CODEX_HOME=~/.codex-web` with `--browser-host-descriptor`, pick "With Automation", JC signs in. Never touches `~/.codex/config.toml`.
- Start from Claude Code with `env -u ELECTRON_RUN_AS_NODE`. Windows CLI `setup` and `service` refuse ("requires macOS"), so the launcher owns the runtime.
- After an upgrade, quit the launcher the installer opens (it launches without `CODEX_HOME=~/.codex-web`, causing "integration journal belongs to ~/.codex-web" and unhealthy bridge) and let `astrapro` start it.
