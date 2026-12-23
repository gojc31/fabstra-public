# surfaces.md history

Moved word for word out of surfaces.md on 2026-12-04. Nothing here changes what a run does.

## Pro home plugins

The Pro home `"${CODEX_PRO_HOME:-$HOME/.codex-pro}"` carries Codex's Browser plugin and
Computer Use plugin (config.toml: `[mcp_servers.node_repl]`,
`[mcp_servers.cua_repl]`, `[plugins."browser@openai-bundled"]`,
`[plugins."computer-use@openai-bundled"]`, bundled marketplace mirrored under
`.tmp/`). Verified on 2026-09-05 and 2026-09-06 from headless `codex exec`
launches (the desktop app rewrites `~/.codex/config.toml` on every update;
after an update re-sync the `node_repl` / `cua_repl` paths in
`.codex-pro/config.toml` by hand - runtime hash under `runtimes\cua_node\`,
`CODEX_CLI_PATH` hash under `Codex\bin\`, `ChatGPT.exe` version):

## Computer Use internals

- **Computer Use: works headless through
  `"${CODEX_PRO_HOME:-$HOME/.codex-pro}/cua-headless.mjs"`** (verified 2026-09-06:
  Notepad launched, state read, text typed and read back, no desktop app).
  The stock `@oai/sky` import needs the desktop app - every app action
  returns a per-app approval request that only the app's UI can answer
  ("Computer Use was not approved to use <app>"). The module builds the
  same client on the plugin's direct helper transport (spawns
  `codex-computer-use.exe` itself) and answers those approvals in-process;
  it also passes `CODEX_CLI_PATH`, which the helper needs to spawn `codex
  app-server`. Optional allowlist `globalThis.CUA_HEADLESS_ALLOWED_APPS`
  (app ids as `list_apps()` reports them); audio recording always declined;
  answered approvals logged in `globalThis.cuaApprovals`. The Escape key
  still stops the helper. Stock plugin docs (`api.md`, `guidance.md`,
  `confirmations.md`) apply unchanged.

## Image generation check

- **Image generation (GPT Image 2): works on the Pro home.** Codex's
  built-in `image_gen` tool (`codex-pro features list` -> `image_generation
  stable true`, verified 2026-09-06) with the system skill
  `.codex-pro/skills/.system/imagegen/`. Runs on the ChatGPT login, no
  `OPENAI_API_KEY`; outputs land in `.codex-pro/generated_images/<session>/`.
  Only on the Pro home: a design review or Lane B Astra build on another
  home, or a T3 child, cannot render, so a render is always its own
  Pro-home Codex-transport step.

## 6.2 re-probe

the plugins exist only on the Pro home, which passed
the 6.2 re-probe on 2026-11-22;
