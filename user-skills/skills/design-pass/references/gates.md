# Gates

Source tags: [FD] frontend-design, [HM] Hallmark, [IMP] impeccable, [AO55] Anthropic, [EMIL] Emil Kowalski, [TS] taste-skill (2026-10), [TS26] TasteSkill v2.6 (`look.mjs` / `taste-copywriting`), [US] unslop (Damir Sokolovsky, CC BY 4.0), [CL] Charles Liu, [EK] Elia Kuratli, [PS] `gemini-frontend-design`, [JC] JC house rules. Credits: [sources.md](sources.md).

Pass/fail checks on the **BUILT** result (run by reviewer, never planner). Keep original gate numbers; mark inapplicable gates `N/A` with their number (never drop or renumber).

**How to run:** Run **Part A (Automated)** first (`look.mjs` + `motion-diff.py`). Fix every automated failure before reviewing **Part B (Reviewer Craft)** by visual inspection (`overview.jpg` / `story.jpg` / `browser-harness`) and diff read.

**Scope subsets:** PAGE = all groups; SCREEN = all groups (Structure = screen layout); COMPONENT = Type, Colour, Copy, States, Responsive, Motion + `6a–6f`, `6h–6j`; EXISTING = Type, Colour, Copy, States, Responsive, Motion, Chrome + `6e`, `6f`, `6h–6j` (other Structure only for added sections); Charts = only when data marks exist; Dashboard screens = SCREEN/EXISTING app screens with no established look (brand guide/`DESIGN.md`/INHERIT outranks -> `N/A (brand)`).

---

## Part A — Automated Gates (`look.mjs` & `motion-diff.py`)

Verify these mechanically first (`node "D:\jc-ui-kit\vendor\taste-skill-v2.6\scripts\look.mjs" <target> --kind <kind>` for unauthenticated localhost/HTML, `browser-harness` + `web-checks` for authenticated pages, `motion-diff.py` for sourced components).

### Responsive, Reflow & Layout Breakage (`look.mjs` 1440 / 1024 / 768 / 390 / 320px)

25. Zero horizontal scroll at 320, 375/390, 768, and 1280/1440 (report root cause; never hide by clipping root). [HM gate 34] [TS26]
25a. Mobile touch feel: inputs >=16px (blocks iOS zoom), full-height shells use `dvh`, sticky bars respect `env(safe-area-inset-*)`, hover styles inside `@media (hover: hover)`, tap targets >=44px (`look.mjs` flags `touch`), and tap highlights cleared where custom press states exist so taps never stick. [EMIL] [TS26]
26. No button, nav/footer link, tab, or CTA label wraps to two lines at 375/390, 768, and 1280/1440. [HM gate 49] [TS26]
27. Image grid tracks use `minmax(0, 1fr)`, never bare `1fr`. [HM gate 50]
28. First viewport holds headline, lede, and primary action at `1280x800` / `1440x900` without scrolling. [HM gate 44] [TS26]
28a. Zero CLS on load and interaction (media/async blocks/skeletons reserve final size; clicks/toggles/loading/validation/tabs never shift neighbors). [EMIL]

### Contrast, Readability & Worst-Case Reflow (`look.mjs` + enlarged-font 320px probe)

7. Prose measure <=75ch at all widths; 60–75ch at 768/1280; available width minus gutters at 375/390. [FD] [IMP]
11. Display type steps clearly above body in scale/weight; headlines wrap cleanly inside container at 320/375/390 without clipping. [HM gate 51] [IMP] [TS26]
12. Body text >=4.5:1; large text, icons, focus rings >=3:1 against computed background (including text inside UI mockups/windows). [HM gate 40] [TS26]
13. Interactive text on its own fill >=4.5:1 in every state (disabled may drop to 3:1). [HM gate 41] [TS26]
23a. Worst-case data holds (`min-width: 0` + truncation/wrapping on long unbroken strings, 0 items, 100+ items, huge numbers, missing optionals, larger browser font at 320px) with no clipping or broken layout. [EMIL] [TS26]
24. Instant visible focus ring (>=3:1, no fade-in; keyboard access verified via `look.mjs` / `--task`). [HM gate 15] [TS26]

### Motion Accessibility & Sourced Parity (`look.mjs` + `motion-diff.py`)

30. Every transform and keyframe has a `prefers-reduced-motion: reduce` fallback (verified in `look.mjs` 320px reduced-motion pass). [HM gate 27] [TS26]
31e. Sourced components move 1:1 with upstream: `python -I D:\jc-ui-kit\scripts\motion-diff.py <upstream> <built>` exits 0 (ports may use `--allow-port` with springs sampled into `linear()` and verified against live source); only brand values differ. Imported Astryx/Lenso packages pin exact versions with zero motion overrides and pass their stack's Verify walk / swizzle `motion-diff` per [components-astryx.md](components-astryx.md) and [components-lenso.md](components-lenso.md). Gates 29 & 31–31d apply to fresh motion only. [JC]

---

## Part B — Reviewer Craft Gates (Visual, Copy & Code Inspection)

### Structure

1. Page shape matches Direction's named macrostructure (or `style.mjs` deal on `OPEN + PAGE`) — not hero -> 3 cards -> CTA -> footer. [HM gate 8] [TS26]
1a. PAGE opens to fit its format: news/blog/docs/directory/tool/CV opens straight into content (no hero banner). Earned heroes clear the 3-second test (<=25 words supporting copy, 1 primary action, no bottom stat/spec strip). Product heroes show real UI / working demo inside first viewport at 1280/768 (starting inside first screen at 375) — never a 50/50 split with decorative abstract media or product pushed below the fold. Other heroes give the headline and lead visual full width, centre, or depth of the viewport. N/A on other scopes. [PS] [TS26]
2. No card nested inside another card; identical cards are not the only structural device. [HM gate 4] [IMP]
3. No eyebrow, kicker, or category label above a heading; heading carries its own weight. [FD] [IMP]
3a. No decorative non-interactive badge/chip/tag above a heading, over an image, or inside a card (plain type instead). Capsules/bordered chips are for controls and real table status cells only. [PS]
4. Numbered markers (`01`/`02`/`03`) only for real sequences. [FD]
4a. No fake telemetry: no decorative "LIVE" dot, "SCROLL" cue, or rotated edge text; live indicators only on live-updating data. [PS]
5. Nav and footer avoid AI defaults (wordmark-left/links-mid/button-right over hairline; 4-link-column footer with social row over hairline). [HM gates 42, 43]
5a. Buttons are not default stadium pills; corner radius is a named Direction choice. [AO55]
6. Sections separate via a decided device (rule, tone shift, real block space), not identical gaps alone. [HM gate 9]
6a. Concentric radii: inner radius = outer radius - padding (square once padding >= outer radius). Optical alignment: icons sit on text visual centre; headings align left edge with body below. [JC]
6b. Dithered / ASCII imagery only when named in Direction. [CL]
6c. Diagrams carry only what aids comprehension; decorative texture fails. [CL]
6d. Metadata tag rows and coloured icon tiles each perform a real job (filter, status, distinction); decorative ones fail. [CL]
6e. Spacing does the grouping (Gestalt proximity, including nesting): OPEN passes use a tokenized 4px-multiple scale (`4/8/12/16/24/32/48/64`); INHERIT passes preserve incumbent spacing tokens (changing an established scale requires JC's approval). On both, inner padding/gaps inside a group stay strictly smaller than parent/outer gaps between groups so each unit reads cleanly without extra boxes or dividers. [CL] [JC]
6f. Icons come from one set, one style (outline or filled), one stroke weight, one size per context. [CL]
6g. Product PAGE shows real product UI (screenshot, live embed, working UI) in or just below first viewport — never abstract stock art. N/A on other scopes. [CL]
6h. Shadows only on floating layers (menus, popovers, dialogs, toasts, drag ghosts); resting surfaces use 1px hairlines or tone steps. No glow, halo, or coloured shadow anywhere; no gradient fill on background, card, or button unless named in Direction. [EK]
6i. Icons only where they speed recognition (status, toolbar, file type) — never beside every label/heading/list item; no tinted icon boxes unless gate 6d passes. [EK]
6j. No unnamed AI flourishes: fanning avatar stacks, coloured left-edge selected-row bars (use neutral fill/text change), green circle checks on every status, or letter-in-rounded-square stand-in logos. [EK]
6k. Marketing/content sections carry <=1 primary button (no auto second ghost/link unless 2 distinct actions exist). Mode, size, filter, or setting pickers use non-button controls (segmented toggle, tabs, radios, switch, select). [PS]
6l. No guessed external image URLs or machine-local paths; imagery is generated into project, drawn (SVG/CSS/canvas), or brief-supplied, distinct per item, sized to container aspect ratio. [PS]

### Type

8. No italic anywhere in the interface; emphasis comes from weight or colour (within gate 9). [HM gate 38a] [JC]
9. No single word/phrase inside a headline accented by italic, bold, or a different colour. [FD]
10. <=3 font families, each with a named role. [HM gate 37]
10a. No default monospace for UI labels/eyebrows/chrome unless content is code or data. [AO55]
10b. PAGE uses <=2 font families (`tabular-nums` on body instead of a 3rd monospace face, except code/docs/terminal); below hero, <=3 body sizes (excluding `<h1>`/wordmark); no text `<13px` in first viewport. SCREEN/COMPONENT keep gates 10 and 11a. [PS]
11a. <=4 font sizes per surface (3 where possible), none `<12px`; further hierarchy via weight/colour/spacing. Overlays count as own surfaces. [JC]
11aa. Default 2 font weights (regular + medium); 3rd weight only if named in Direction. Every size/weight comes from the block's scale (no stray sizes). [EK]
11b. Instrument Serif only if named in Direction. [CL]
11c. Sentence case for labels, table headers, captions; uppercase tracked labels only if named in Direction. [US]
11d. `text-wrap: balance` on headlines/subheads, `text-wrap: pretty` on body; no single-word orphan headline line at 375/768/1280. [CL]
11e. Changing or column-aligned numbers (counters, prices, timers, totals, stats) set `font-variant-numeric: tabular-nums` (tables also obey gate 44). [CL]
11f. Body paragraphs and body lists share one size (no oversized lead paragraph or shrunk caption list). [PS]

### Colour

14. No gradient text anywhere (including `background-clip: text`). [HM gate 2] [IMP]
15. Black is black; tinted near-black (`#0B0B0B`, `#111`) is not a default. [FD]
15a. Cream/off-white ground only if named in Direction. [AO55]
15b. No reflex palettes (cream + rust/terracotta; dark slate + neon purple glow); draw palette from subject's real materials/setting and name in Direction. [PS]
16. Every colour, `font-family`, and layout spacing step references a named token (4px-multiple scale on OPEN passes; incumbent scale on INHERIT passes); no inline hex, `oklch()`, raw font stack, or arbitrary off-scale spacing values. [HM gate 48] [JC]
16a. Surfaces stay neutral; accent only on active/selected/focused, the 1 primary action, and Direction's named Moments. [EK]
16b. Production-build token parity: >=1 Verify screenshot comes from production build; tinted grey/`oklch()` hue shifts (greys turning pink) fail. [EK]

### Copy (`taste-copywriting` + House Rules)

17. Every number, testimonial, logo, and customer count is brief-supplied or a marked placeholder (label scripted demos/samples; never invent outcomes, timings, urgency, or proof). [HM gate 46] [TS26]
17a. Brief records, field values, status names, and named people/actions stay verbatim; the action the brief names is the primary control where it appears. [JC]
18. Consistent action naming end-to-end (`Publish` button -> `Published` toast; `"Send"` must send). [FD] [TS26]
19. Action-led controls (2–4 plain words naming action + object, e.g. `Save changes`, not `Submit`); errors name what changed, the smallest fix, and the affected item on retry, and never assume success when result is unknown. [FD] [IMP] [TS26]
20. No placeholder names (Jane Doe, John Smith) or startup clichés (Acme, Nexus, Unleash). [HM gate 19]
21. No `->` or `→` appended to link/button text. [FD]
21a. Separate inline items by layout or plain punctuation (comma, en dash range) — never middle dot `·` in rendered UI copy (stylesheet comments exempt; grep markup/UI strings only). [JC]
21b. Every line of copy earns its spot: concise labels in the audience's vocabulary, no restating labels/headings, and no helper/explainer/source blurbs under fields, charts, or sections unless omitting it causes misreading or error (unit, password rule, destructive consequence, action limit). [JC] [TS26]
21c. No trailing full stops on headlines, subheads, labels, buttons, or captions (multi-sentence prose only; a title's full stop passes only where Direction names it). [US]
21d. Deltas state baseline (`+12% vs last month`, never bare `+12%`). [US]
21e. Uniform number precision per kind (`$48,210` beside `$124,860`, not `$124,860.40`; round once from raw counts). [US] [TS26]
21f. Headlines name this specific product, audience, or concrete fact (cut slogans and setup questions) — never generic lines fitting any product. [CL] [TS26]
21g. No AI filler words (`seamless`, `elevate`, `reimagined`, `unlock`), adjective stacks, em dashes, or spaced en dashes (brief's own copy stays verbatim). Headings lead with user benefit, not raw specs. [PS]

### States

22. Interactive components ship all 8 states: default, hover, focus-visible, active, disabled, loading, error, success. [HM gate 26]
23. Screens ship loading, empty, and error states with real copy (never a bare spinner). [IMP]
24a. OTP fields submit on last digit, set `autocomplete="one-time-code"`, and show typing/checking/error/success feedback. [CL]

### Fresh Motion (Sourced items use gate 31e in Part A)

29. One authored motion moment — not fade-and-slide entrances on every section. [FD] [IMP]
31. *(Fresh motion only; sourced items use 31e.)* No `transition: all`, no uniform hover-scale, and no unearned bounce/overshoot on UI state (momentum gestures like flick/drag-to-dismiss may settle on spring bounce `0.1–0.3`, damping `~0.8`). [HM gates 10-12] [EMIL]
31a. No `ease-in` entrances or exits; use `ease-out` both ways with exit shorter than entrance (explicit `motion-craft` curves like Sonner 400ms `ease` pass). [EMIL]
31b. Scaling entrances start at `scale(0.9–0.97)` + `opacity: 0`, never `scale(0)` (translation-only and `clip-path` reveals pass). [EMIL]
31c. Popovers/dropdowns/menus/tooltips scale from trigger (`transform-origin` at trigger); modals stay centred. [EMIL]
31d. Keyboard-started or 100+/day actions (shortcuts, Escape, command palette toggle, arrow nav) change state with no animation (form field focus excluded). [EMIL]
31f. Every fresh interactive element answers pointer and keyboard (hover, press, eased state transition within 31–31d). [JC]
31g. Silent actions (copy, save, add, send) confirm in-place on the control itself (check, "Copied") briefly animated within gates 31–31d, not only in a distant toast. [CL]
31h. Fresh UI motion runs `<300ms`, pressables scale to `0.97` on `:active`, and list/card entrances do not stagger unless Direction names that one moment. [EK] [EMIL]

### Chrome

32. No hand-drawn browser/phone/terminal/IDE chrome (real screenshot in `<figure>` or nothing). [HM gate 47]
33. Theme browser surfaces (selection, caret, scrollbar, focus ring, underline offset, tabular numerals) from palette. [IMP]
34. Every decorative element has a semantic anchor; cut meaningless ornaments. [HM gate 45]
34a. End every build with a cutting pass listing what was removed (or `"nothing to cut"` + reason): redundant subtitles, unasked badges, extra shadows, icons on every label, competing effects. [EK]

### Charts

35. One accent + neutrals carries series; colour encodes data, never decorates. [IMP]
36. No 3D, donut spaghetti, or dual axes; mark matches comparison. [IMP]
37. Multi-metric dashboards use 1 chart per series or shared small-multiples; <=4 series per chart. [IMP]

### Dashboard Screens

38. Colour only on data, status, and 1 primary action (<=5% coloured pixels); main data element holds the screen's hue. [TS]
39. KPIs are type, not tiles (no tinted icon circles or KPI sparklines); largest figure answers the screen's question first. [TS]
40. Flat surfaces: 1px border or 1 tone step on cards, never shadows. [TS]
41. No hero header on app screens: title <=24px, no welcome greeting. [TS]
42. Single-series charts have no legend; 3–7 faint gridlines or none. [TS]
43. Active nav recedes (neutral grey fill or text-colour change, never a coloured pill). [TS]
44. Tables use rules and alignment: no zebra stripes, no header band, right-aligned tabular numbers. [TS]
45. Honest data states: `0` prints `0`, missing prints grey dash, empty sections keep frame; totals/deltas recompute from displayed values and explain when counts and rates move apart (check denominator). [TS] [TS26]
46. Real/realistic data, every briefed block on first screen, blocks share left/right edges with no dead strip. [TS]
47. One chart clearly leads in size; non-trend data uses a figure, ranked list, or table (small-multiples = 1 chart; gate 37 applies). [US]
