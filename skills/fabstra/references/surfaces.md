# FabStra browser and desktop surfaces

Contents: Browser and desktop surfaces (Codex transport on the Pro home only); jev-ultrafast - read-only browser goals on any non-blocked host; Codex surface rules (Pro home)

Reached from: fabstra SKILL.md - browser QA, "use computer use", or a concept render

The Codex transport these surfaces launch through: transport.md.
Dated checks and internals: archive/2026-12-04-surfaces-history.md.

## Browser and desktop surfaces (Codex transport on the Pro home only)

The Pro home `"${CODEX_PRO_HOME:-$HOME/.codex-pro}"` is the only home with Codex's Browser
plugin, Computer Use plugin and image generation; all three run from headless
`codex exec` launches. The desktop app rewrites `~/.codex/config.toml` on every
update; after an update re-sync the `node_repl` / `cua_repl` paths in
`.codex-pro/config.toml` by hand - runtime hash under `runtimes\cua_node\`,
`CODEX_CLI_PATH` hash under `Codex\bin\`, `ChatGPT.exe` version.

- **Browser plugin, Chrome backend: works headless.** Astra drives its own
  Chrome - data dir `%USERPROFILE%\ChromeAstra`, desktop shortcut "Astra
  Chrome", Codex extension instance `bcb4ef71-2587-45b8-a174-4655537d3a66`.
  The Pro home's node_repl env pins that instance and sets
  `BROWSER_USE_SECURITY_MODE=disabled-for-local-testing`, which skips the
  site-safety check and the per-action consent prompt (a shell launch has
  nobody to answer them). Your main Chrome may also carry the extension; the pin
  is honoured only by URL-based selection, so the spec must force it.
- **In-app browser: does not work headless** ("Browser is not available:
  iab"); it lives only inside a thread the app window hosts.
- **Computer Use: works headless through
  `"${CODEX_PRO_HOME:-$HOME/.codex-pro}/cua-headless.mjs"`.** The module answers the
  per-app approvals itself, so the allowlist
  `globalThis.CUA_HEADLESS_ALLOWED_APPS` (app ids as `list_apps()` reports
  them) is the consent. Answered approvals are logged in
  `globalThis.cuaApprovals`; audio recording is always declined; the Escape
  key still stops the helper. The stock `@oai/sky` import fails headless
  ("Computer Use was not approved to use <app>"). The stock plugin docs
  (`api.md`, `guidance.md`, `confirmations.md`) apply unchanged.
- A Claude seat and the 8319 API seat have neither surface: there browser work
  is browser-harness (global CLAUDE.md).
- **Image generation (GPT Image 2): only on the Pro home.** Codex's built-in
  `image_gen` tool with the system skill `.codex-pro/skills/.system/imagegen/`
  runs on the ChatGPT login, no `OPENAI_API_KEY`; outputs land in
  `.codex-pro/generated_images/<session>/`. A design review or Lane B Astra
  build on another home, or a T3 child, cannot render, so a render is always
  its own Pro-home Codex-transport step.

## jev-ultrafast - read-only browser goals on any non-blocked host (first choice, Claude-harness only)

For browser tasks on a Claude session only; Astra's own Chrome and the Codex
Browser plugin are untouched by this rule ("Codex surface rules (Pro home)").

A read-only navigate/click/read goal goes to
`jevgo --url <url> --goal "<goal naming the path>"` first, on any start URL
except the hosts in `$JEV_ULTRAFAST_HOME/jc/blocked-hosts.txt`
and private addresses.
- Name the path in the goal: Jev gives up when the target is below the fold.
- `--close` closes the tab the run opened; leave it off to inspect the tab first.
- It prints one JSON line (status, final URL, page title, target/tab and session
  ids, action and decision counts, cost, error, a short history tail that can
  echo the page's own button and link labels). That line is a
  navigation-and-cost record, never proof of what the page says.

| Exit | Meaning | What to do |
|---|---|---|
| 0 | done | check the content, below |
| 1 or 2 | blocked or budget; error | browser-harness for the same goal |
| 3 or 4 | login wall; blocked host or private address | stop, never a browser fallback: tell JC |

Content check, always before trusting the page: with browser-harness,
`switch_tab(<target_id from the JSON line>)` on the tab the run left open, read
its body text (`js("document.body.innerText")`), check it for the facts the goal
needed, then close only that tab. A failed content check also falls back to
browser-harness for the same goal. `sitecheck [suite]` (a suite's whole site
set) and `jc/jev_suite.py`'s `inspect()` check NAVIGATION only - URL/path,
in-view section ids, the `h1`, a missing-article flag - so they can pass on a
page whose body text never mentions what the goal was looking for.

Never: JC's personal accounts, banking, social/DMs or Slack, forms that
submit, typing credentials, a blocked host or a private address - JC owns the
blocklist. Client sites, dashboards and platforms are allowed (JC, 2026-10-11).

## Codex surface rules (Pro home)

Surface jobs launch with the gate seat's model and an explicit effort, the
effective one (the rubric row's or the user's effort word; xhigh on a
build in the xhigh six - phases.md, "Effort rubric (Sol and Astra)"):
`--model gpt-6.3-astra` (sole Codex seat). A cooling
or rejected surface job never leaves the Pro home; when no route is left on the Pro home
the surface is reported unavailable (no Fable or Claude seat stands in for a
surface).

**Launch:** one background Bash call (timeout 3400000), cwd = the project
directory, always on the Pro home, never through the picker; `$C` as in
transport.md, "Codex transport". Browser and Computer Use jobs run it
read-only, as written; only a concept render adds `--write` after `--fresh`.
```bash
H="${CODEX_PRO_HOME:-$HOME/.codex-pro}"
O=$(CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" task --background --fresh --model gpt-6.3-astra --effort <effort> --prompt-file <scratch>/fabstra-surface-<name>.md); L=$?; printf '%s\n' "$O"
J=$(printf '%s\n' "$O" | grep -oE "task-[a-z0-9]+-[a-z0-9]+" | head -1)
[ "$L" = 0 ] && [ -n "$J" ] || { echo "surface launch failed - Pro home only, no other home"; exit 4; }; echo "job=$J"
CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" status "$J" --wait --timeout-ms 3300000 --poll-interval-ms 30000 --json
```
The report: `CODEX_HOME="$H" CODEX_DIRECT=1 node "$C" result <job-id>`.
Waiting: transport.md, "Codex transport", step 1.

- **Web page work** (dashboard QA, latency, bug hunting, forms) -> Codex
  side on the Pro home. Before launch, confirm Astra's Chrome is running
  (PowerShell `Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object CommandLine -like '*ChromeAstra*'` returns a row; `tasklist` shows no command lines);
  if not, start it with the desktop shortcut's command, in PowerShell:
  `& "C:\Program Files\Google\Chrome\Application\chrome.exe" --user-data-dir="%USERPROFILE%\ChromeAstra" --no-first-run --no-default-browser-check`.
  Spec lines, verbatim: `Surface: Browser plugin, Chrome extension backend.
  Not the in-app browser, not Computer Use, not browser-harness. Select
  the browser ONLY with agent.browsers.getForUrl(<first url>) - never
  get('chrome'), never by id (ids swap between runs). GATE: if the
  selected entry's metadata.extensionInstanceId is not
  bcb4ef71-2587-45b8-a174-4655537d3a66, stop, open nothing, report the
  mismatch. Open new tabs only; close every tab you opened. Stop at any
  login page and report; never type credentials.` Because the consent
  prompt is off on this path, every outward-facing step (submit, send,
  pay, delete, account change) is written into the spec as a hand-off to
  the user, never left to the run.
- **Concept renders** - only when the task is design, dashboard, or UI/UX
  work (a screen, a component set, a landing page, a visual direction) and
  either the layout is undecided in Phase 1 or the user asks for a mockup,
  hero, or illustration. Any other task, or any UI task whose direction is
  already fixed by a design system or an existing screen: no render. The
  render is a reference for the builder, never the deliverable - the
  dashboard still ships as code. Run it as one job on the
  Pro home (the block above plus `--write`, at the effective effort above, high by default)
  before the builder brief. Spec lines,
  verbatim: `Surface: built-in image_gen tool via the imagegen system
  skill, built-in mode only - never the CLI fallback, there is no
  OPENAI_API_KEY here. One render per named screen or variant, at most 3
  per run. Copy each chosen output from $CODEX_HOME/generated_images/ to
  <project>/design/renders/<screen>-v<N>.png; never overwrite an existing
  file. Report the final paths and the revised prompt for each.` Then put
  the render path in the builder blueprint as `Visual reference:` and log
  each render in RUN.md. "image_gen unavailable" or any fallback offer in
  the report: do not approve the CLI path, report the text, proceed without
  a render.
- **"use computer use"** - only when the user says it. Codex side on the
  Pro home, headless, `-s read-only` like the browser runs (workspace-write
  hangs the node_repl kernel at setup). Before launch, tell the user the run
  takes the mouse and keyboard and to stay off both until the report lands,
  and name the apps the run may touch. Spec lines, verbatim: `Surface:
  Computer Use, headless. Initialize with exactly:
  globalThis.CUA_HEADLESS_ALLOWED_APPS = "<app ids, comma-separated - never empty; ask the user if unknown>"; if (!globalThis.sky) { const { sky } = await
  import("<CODEX_PRO_HOME as an absolute forward-slash path>/cua-headless.mjs");
  globalThis.sky = sky; } - never import "@oai/sky" directly, never use the cua_repl server.
  Then follow the computer-use plugin's docs/guidance.md and docs/api.md.
  Target window: <exact title>. Observe with get_window_state before every
  action; act only inside the target window; never activate or touch
  another window; never use the Windows key. Every step in
  docs/confirmations.md's hand-off or always-confirm lists is a hand-off to
  the user, not an action. End the report with JSON.stringify(
  globalThis.cuaApprovals).` Because the per-app prompt is answered
  in-process, the allowlist and the hand-off lines are the only consent
  the user gives - write both every time. Without the phrase, Computer Use
  is never used.
- **Native Audio & Video QA (`gpt-6.3-astra`, 2026-12-12):** GPT-6.3 Astra reads raw audio and video natively without a transcription or frame-slicing pipeline.
  - **Audio QA** (VAPI / voice agents / client call recordings): feed the raw `.mp3`/`.wav` recording directly to Astra to audit speaker tone, hesitation, barge-in interruptions, latency gaps, and background noise that transcripts miss (follow client privacy rules before any external call).
  - **Video & Motion QA** (UI animations, scroll/parallax, client Loom repros): pass screen recordings directly to Astra so it inspects frames at adaptive FPS for layout shift, flicker, timing jank, and exact bug-repro steps; for code-driven 2D/3D/WebGL animations, ask Astra to verify physics and frame-to-frame motion between edits.
- Any "not available" / "not approved" / "declined permission" text in a
  report: do not retry or substitute a surface; report the exact text.

