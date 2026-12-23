# Blueprint section

State, under the block: "paste under the builder spec's Conventions; the reviewer spec gets Gates + Verify".

```
## Design (from design-pass)

Pass: <CLIENT | INTERNAL> · scope <PAGE | SCREEN | COMPONENT | EXISTING> · <INHERIT | OPEN>

Rules (binding):
  The brief's pinned words override every rule below. No eyebrow or kicker label above a heading. No numbered section markers unless the content is a real sequence. No `->` or `→` glyph appended to link or button text. No italic anywhere. No helper or explainer text under labels, fields, charts or sections, except a few words without which the user would misread a number or make an error (gate 21b). No invented metrics, testimonials, logos, or names. Colours and fonts only from the Tokens block.

Direction:
  Style deal: <style.mjs id + subskill + seed (OPEN+PAGE), or "n/a - non-OPEN/PAGE">
  Genre: <editorial | modern-minimal | atmospheric | playful>
  Macrostructure: <name, or "n/a - component scope">
  Principles: <one>; <two>; <three>
  Boldness: <the one element that carries it; everything else stays quiet>
  Alignment: <left | centred | justified>
  Changed at review: <what landed on a saturated default and what replaced it, or "none">

Tokens (proposed):
  <--color-name: #hex — role>        (4-6 lines, one role each)
  <--font-display: Face — role>
  <--font-body: Face — role>
  <spacing scale, radius, motion tokens the surface needs, or "none">
  (INHERIT pass: replace this whole sub-block with "inherit: <path to DESIGN.md / tokens file>")

Root overflow: <the decision for this surface, and why>

References (0-2 rows; write "none - no external references" when empty):
  1. <source: inspicado | inspo> · <id or slug> · <canonical url> · take this: <the one structural/flow decision being borrowed>
  2. <source: inspicado | inspo> · <id or slug> · <canonical url> · take this: <the one structural/flow decision being borrowed>
  (INHERIT pass: rows are incumbent paths plus the screenshot taken, e.g.
   "src/routes/settings/+page.svelte · <scratch>/incumbent-375.png · take this: the surface's own rhythm")

Layout (first viewport):
  <ASCII wireframe - boxes, labels, what sits where and at what scale>

Components (one line per interactive component, by references/components.md, each written out in full, or "none" when the surface has none):
  Stack: <React | the framework> [+ Astryx <version> | + Lenso <version>] + <Tailwind | Tailwind <3 | 4> when Astryx is present | plain CSS> + <shadcn | no shadcn> · from <the signals: package.json react, tailwind.config.*, @import "tailwindcss", components.json, @astryxdesign/core, @lenso/ui, the brief, or "none found">
  <component>: inherit <path> · affectUI gap: <what affectUI's nearest item lacks for this role, or "no affectUI item for this role"; on Astryx, Lenso and section 5 stacks the line ends at the path>
  <component, or a whole surface from an affectUI Pro app screen>: <the components.md shape for its source, stack and pass>
  affectUI considered: <role> - <slug> taken; <slug> no fit: <reason>; ... (or "none - <why>" when the stack takes affectUI as a checklist only)
  affectUI migration candidates: <each untouched incumbent path the pass saw that an affectUI item covers, for /affectui-migrate in reviewed batches, or "none">

Platform (from SKILL.md step 5d; one line per binding rule, or "none" when 5d did not apply, or "lookup failed (<reason>)"):
  <pattern>: <rule> [mwg <id>]
  <pattern>: conflict - <what wins and why> [mwg <id>]

Gates (reviewer runs these on the built result; each gate keeps its number from gates.md; one that does not apply is written N/A with its number, never skipped or renumbered):
  1. <gate text> [<source tag>]
  1a. N/A (<why>) [<source tag>]
  <... the scope's subset from gates.md, every gate under its own number there>

Verify:
  Automated local QA (default for unauthenticated localhost or built HTML — run first, inspect overview.jpg + story.jpg + report.json via read_file):
    node "D:\jc-ui-kit\vendor\taste-skill-v2.6\scripts\look.mjs" <localhost-url-or-html> --kind <site|product|place|portfolio|software|dashboard> [--full] [--root <dist>]
    Checks 1440, 1024, 768, 390, and 320px (with enlarged browser fonts + reduced motion), clipped text, overflow, and contrast natively on Windows. Localhost/loopback or trusted local HTML only (never live client URLs). Report every FAIL/REVIEW row with root cause.
  Interactive / authenticated QA (pages behind login, dark-mode toggle walks, or live flows):
    Screenshot at 375, 768, 1280 through browser-harness (in light and dark when the surface ships both). First navigation is new_tab(<url>) or own_tab(<url>); never goto_url.
    For pages behind login where look.mjs cannot authenticate, run plain web-checks <url> in JC's Chrome (or web-checks --sandbox <localhost url> when WSL audit parity is explicitly requested; single-theme: --skip color-scheme; hidden dialog: --dialog-selector <css>).
  affectUI QA, when the build uses affectUI (run in the project, whose .claude/skills/ holds the affectUI Pro skills; read-only unless this blueprint delegates fixes; beside the Gates, never instead of them): /affectui-audit and /affectui-break after every such build; /affectui-focus when the surface has keyboard paths; /affectui-responsive when it has breakpoints. Each finding is a finding for the builder. Otherwise: "affectUI QA: N/A (no affectUI)".
  <any surface-specific check: a state to exercise, a flow to walk; a data grid's keyboard walk, copied from its Components line>

Do-not-touch:
  <files, routes, components, copy, tokens the builder must leave alone, or "none">
```
