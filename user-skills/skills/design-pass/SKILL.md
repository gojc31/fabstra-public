---
name: design-pass
description: "UI design planning for any task that adds or changes a user-facing surface - page, screen, component, dashboard, landing section, form, empty or error state. Uses affectUI Pro first on React 19 UI, TasteSkill v2.6 (style.mjs for OPEN+PAGE openings, look.mjs for 5-viewport local QA, taste-copywriting for UI copy), plus Inspicado, TasteLab, Hallmark, impeccable, and frontend-design as references. Hands off read-only audits/critiques/copywriting; polish and redesign run through this skill's blueprint. Not for backend, data, or non-UI prose work."
version: 2.0.0
user-invocable: true
argument-hint: "[brief | component <name> | existing <path> | audit <path> | record]"
---

# design-pass (v2)

Plans one user-facing surface and emits a blueprint block a builder subagent can execute. **It plans; it never builds.** When `frontend-design`, `impeccable`, `hallmark`, or `taste-copywriting` would also fire on a new-UI request, `design-pass` runs first and loads them as reference (direct invocation via Step 1). Sources index: [references/sources.md](references/sources.md).

**Seat split** (delta over `AGENTS.md` / `auto-orchestrate`):
- **Primary UI Designer & Builder (client + own repos):** `gpt-6.3-astra` (`high`, authorized native Codex; `affectUI Pro` first on React 19 + shadcn; native PNG/video inspection; opt-in `persistent` for own-repo motion polish).
- **Backup / Second `OPEN`+`PAGE` Opinion:** `Fable 5.2` (`high`), or `Opus 5.5` (`high`, direct Claude logins on clients; AG Claude bucket on own repos only).
- **Tiny `EXISTING`/`INHERIT` Tweaks & Round-1 QA:** `Gemini 4 Neon` (`high`). Neon always audits Astra's actual diff and rendered PNGs/states (including `look.mjs` output) to catch UI facades (unwired handlers, hardcoded fake data, dropped states) and rejects with `file:line`.
The block's direction stands at later gates; reviewers report only what will not work.

## 0. Client gate

Client work runs on the brief as given — no airlock wash or placeholder tokens (JC, 2026-10-31). **No client identifier (client, person, or product name) may reach any external tool argument or offline CLI seed** — not Inspicado/Inspo, not `style.mjs`, not Modern Web Guidance, not web search. State one line: `Pass: CLIENT` or `Pass: INTERNAL`.

## 0b. Plain-English brief translation (automatic)

Before planning or auditing, check [references/plain-to-pro-glossary.md](references/plain-to-pro-glossary.md):
- Translate casual feel-based critiques ("cleaner", "too busy", "feels off", "hard to scan", "upgrade UI/UX") into concrete UI/UX terms inside Direction, and state a 1-line plain-English summary in your reply.
- Apply all **6 automatic UX guardrails** from Part 2 alongside `gates.md` (44px touch targets, zero CLS, overflow/fallback resilience, forgiving persistent-label forms, wayfinding/back-state preservation, colour-never-sole-signal + a11y basics).
- Ask a clarifying question only when two genuinely opposite directions exist and the brief implies neither (e.g., dense `tool` vs spacious `friendly` register); otherwise decide and move.

## 1. Terminal verbs

Match the request here first (after Step 0 passes).

**READ-ONLY** (orchestrator runs and stops; edits no product file):
| Request | Hand off to |
| --- | --- |
| Critique or audit existing surface | `impeccable critique\|audit <target>` (`.impeccable/` snapshot allowed) |
| Diagnose janky/off motion | `impeccable audit <target>` with `{{SKILLS_DIR}}\impeccable\reference\motion-craft.md` (Never ship table + Fix order) |
| Slop score | `hallmark audit <target>` (ranked punch list) |
| Design DNA from URL/screenshot | `hallmark study <screenshot \| URL>` — never on an affectUI page (Rules: affectUI from code) |
| Quick 5-viewport local QA | `node "D:\jc-ui-kit\vendor\taste-skill-v2.6\scripts\look.mjs" <localhost-url-or-html> --kind <kind>` (local/loopback only; inspect `overview.jpg` + `report.json`) |
| UI or landing copy rewrite only | `{{SKILLS_DIR}}\taste-copywriting\SKILL.md` |
| Review affectUI in a project with `.claude/skills/affectui/` | `/affectui review` ([references/affectui.md](references/affectui.md)) |
| QA a build using affectUI | After EVERY affectUI build: affectUI QA line in [references/blueprint-section.md](references/blueprint-section.md) |
| Charts / data tiles / dashboard numbers | Built-in `dataviz` skill if present, else Charts gates in [references/gates.md](references/gates.md) |

**MUTATING** (continue Steps 2–6 to emit blueprint block, then delegate with bounded spec; defer `DESIGN.md`/`.hallmark/log.json` to Step 7):
| Request | Hand off to |
| --- | --- |
| Polish or other impeccable transform (`bolder`, `quieter`, `distill`, `harden`, `clarify`, `adapt`, `optimize`, `animate`) | Builder cites `{{SKILLS_DIR}}\impeccable\reference\<verb>.md` (`animate` also cites `motion-craft.md`) + blueprint block |
| Structural redesign keeping IA & copy | Builder cites `{{SKILLS_DIR}}\hallmark\references\verbs\redesign.md` + blueprint block (`impeccable` preserve rules still bind: routes, component ownership, copy intent, brand, IA) |

Visual-target builds ("match this", Figma/screenshot/REA rebuild) continue at Step 2 and also load [references/reference-builds.md](references/reference-builds.md). Everything else continues at Step 2.

## 2. Scope

Name one scope in one line:
- **PAGE:** public URL; visitor decides and acts; brief names sections rather than controls.
- **SCREEN:** signed-in user; brief names a task + data moved; loading/empty/error states included.
- **COMPONENT:** one element (<30 words, single file, "just the X").
- **EXISTING:** target file already has a palette/type stack; brief says add, fix, or match.
If PAGE and SCREEN both fit, ask: *is the visitor deciding, or working?*

## 3. What is already true

Inspect what the surface commits to first: `DESIGN.md` or `tokens.css`, entry stylesheet tokens, one representative component, and a screenshot of a running page if available. Missing `DESIGN.md` does not make a coherent codebase greenfield.
- **INHERIT** (established world; every EXISTING and most COMPONENT passes): skip Step 4 and Step 5 direction-picking (including `style.mjs`). References are incumbent file paths + screenshot; resolve only the new piece's composition, hierarchy, states, and fit. Never restart an established world; durable design-system changes require JC's approval.
- **OPEN** (no visual authority): full pass.
On EXISTING polish/cleanup: read honestly first — heavy slop takes the full pass; light slop fixes only findings inside the existing brand; no slop stops with 2–3 optional refinements.

## 4. Evidence (OPEN + PAGE/SCREEN only)

Skip on INHERIT, COMPONENT, and EXISTING unless external flow/pattern references are explicitly requested. One pass, never repeated. Step 0 binds every query (generic English domain/pattern words only).
- **Primary — Inspicado MCP** (read-only public catalog; visual/flow reference only, never for `affectUI` items, never copied 1:1): `get_capabilities` once per session -> <=2 targeted searches (`limit: 4–6`, `search_pages`/`search_sections` for PAGE, `search_screens(..., diverse: true)`/`search_flows` for SCREEN) -> inspect 1–2 winners with `get_screen`/`get_flow`/`get_resource` before citing.
- **Fallbacks (terminal — log `"none - no external references"` and proceed to Step 5):** Inspicado absent, `401`, `verification_required` (pause; share `https://inspicado.com/verify` only if user asked for Inspicado; never bypass), or empty matches. *(Legacy `inspo-mcp` stays off globally unless explicitly connected as OPEN+PAGE fallback.)*
References sub-block takes 0–2 canonical URLs recording only the specific structural/flow decision borrowed.

## 5. Direction

Load `frontend-design` and `{{SKILLS_DIR}}\taste-copywriting\SKILL.md` as reference only; never run `frontend-design`'s build step. Tokens here are **PROPOSED** (live in blueprint block, never `DESIGN.md`).

**(a0) TasteSkill v2.6 Opening (`OPEN + PAGE` only; skip on `INHERIT`, `EXISTING`, `SCREEN`, `COMPONENT`):**
- Run from session scratch (Node 22+; Step 0 binds — generic public English words only, zero client/brand names):
  1. `node "D:\jc-ui-kit\vendor\taste-skill-v2.6\scripts\style.mjs" <site|product|place|portfolio|software> "<trade, distinctive facts, desired action>" [--media photo|work|film|ui|model|data|type]`
  2. Keep ~5 fits, drop conflicts, repeat **once** with `--from id,id,... --start --type` (add `--story` for full pages; `--count 3 --sheet` when exploring alternatives; `--title`/`--words` to fit real headings across 15 widths).
- Read the named subskill guide under `D:\jc-ui-kit\vendor\taste-skill-v2.6\subskills\` and record the chosen `id + subskill + seed` in `Style deal:`. Do **not** copy TasteSkill's legacy v2.5 `public/assets` JS kit into React/Next apps; translate the dealt composition, type scale, and opening rhythm into the project's stack and Step 5(c) components.
- Optional bespoke generators (any scope when brief calls for custom craft): `button.mjs` (crafted CSS CTA), `sign.mjs` / `cast.mjs` (drawn wordmarks/lettering), `ink.mjs` (duotone art), `rates.mjs` (dashboard count-vs-rate tables) in `D:\jc-ui-kit\vendor\taste-skill-v2.6\scripts\`.

**(a) The plan (compact):**
- **SCREEN register:** technical/ops -> dense **tool** ([register-tool.md](references/examples/register-tool.md)); business-owner/client -> spacious **friendly** ([register-friendly.md](references/examples/register-friendly.md)). Ask if audience is unspecified.
- **4–6 named hex colours + roles:** compute WCAG contrast of every implied text-on-fill pair with a short scratch script (never by eye) and write the ratio beside each token. Every planned text pair clears **>= 4.5:1**.
- **Timed dismissals:** minimum **10s** with persistent inline alternative, or no timer.
- **Copy & fixed brief data:** follow `taste-copywriting` (3-second hero, 2–4 word action-object buttons, honest error/retry recovery, reconciled dashboard counts/rates). Keep brief records, field values, status names, and named people/actions verbatim.
- **1–2 typefaces** with clearly distinct roles; **spacing scale** (`4/8/12/16/24/32/48/64` on OPEN; incumbent tokens on INHERIT) using nested Gestalt proximity (`inner < outer`).
- **ASCII wireframe** of first viewport + alignment (`left` / `centred` / `justified`), **3 principles**, **one bold element**, and on OPEN passes: **World**, **Moments** (1–2), **Signature** (1). Concrete character words only — ban *clean, modern, sleek, minimal, premium*.
- **Anti-local-minima rule (TasteLab / rethink):** when exploring blank-slate OPEN options or after a "feels off" rejection, diverge across **2–3 structurally distinct paradigms** (via `tastelab` MCP, `style.mjs --count 3 --sheet`, or `ab-vote`) before framework code.
- **Hallmark genre** (`editorial`, `modern-minimal`, `atmospheric`, `playful`) + **macrostructure** by name (COMPONENT skips macrostructure and requires all 8 interactive states).

**(b) Pre-flight review:** check against `frontend-design`'s 5 saturated-default clusters and Hallmark's structural-variety rule (plus `style.mjs` anti-repeat history on `OPEN + PAGE`). Replace any unpinned saturated default and log it in one line.

**(c) Components (all scopes when interactive):** Load [references/components.md](references/components.md). **Core rule:** **affectUI Pro** is recorded as owned and no other paid tier is — affectUI (free + Pro, Pro first inside it) is the #1 source on React 19 surfaces (except Astryx/Lenso whole-system stacks), installed via `@affectui` registry and kept as delivered (Pro never ported/edited; never stored in kits/skill folders; see [references/affectui.md](references/affectui.md)). Every interactive component gets its full line and `affectUI considered:` entry (or `none`).

**(d) Platform guidance (interactive/platform patterns only):** Run in **Git Bash** with `DISABLE_TELEMETRY=1` and pinned `@1.0.1`, generic English queries only (Step 0): `search` -> pick <=3 ids -> `retrieve <ids> > "<scratch>/mwg-<topic>.md"` -> copy binding rules into `Platform:` citing `[mwg <id>]`.

**(e) Interaction craft (on demand):** Only for rich `SCREEN`/`COMPONENT` interactions (nested menus, drag/sliders, optimistic mutations, streaming lists, AI controls), load [references/interaction-vocab.md](references/interaction-vocab.md) and include 2–4 concrete feel behaviors.

## 6. Emit the blueprint block

Fill every slot in [references/blueprint-section.md](references/blueprint-section.md) (`none` if empty, never blank). Copy the scope's gate subset from [references/gates.md](references/gates.md) keeping original numbers (`N/A` with number for inapplicable gates).

## 7. Record (post-review only; `design-pass record` runs this alone)

Delegate to one Haiku task following [references/record.md](references/record.md):
- **`DESIGN.md` (<=45 lines):** create only on OPEN when absent; when adding a surface to an existing `DESIGN.md`, back up as `DESIGN.md.bak-<YYYY-MM-DD>` and append `## Surface: <name>`. EXISTING/INHERIT writes no `DESIGN.md`.
- **`.design-pass/log.md`:** append one line per `references/record.md` (and `.hallmark/log.json` on PAGE/SCREEN `hallmark redesign`).

## Rules

- **Brief wins** over every rule here (including pinned defaults and `style.mjs` deals).
- **affectUI from code, never images (JC, 2026-12-02):** never screenshot `affectui.com` to pick or rebuild an item; never install into a client repo during `design-pass`.
- **Reference-only sources:** never enter Hallmark's 3-question gate, `impeccable`'s concept-seed tournament, or TasteSkill's v2.5 kit/Stop-hook workflow from here.
- **No invented proof:** unprovided metrics, testimonials, logos, or counts ship as marked placeholders or another layout.
- **Root overflow** is decided explicitly per surface (no blind `overflow-x: clip` hiding bugs).
- Write nothing outside session scratch until Step 7.
