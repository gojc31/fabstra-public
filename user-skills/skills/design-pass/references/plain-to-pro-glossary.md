# Plain-English to Pro UI/UX Glossary & Automatic Brief Translator

**Purpose:** JC prompts in plain English, not design jargon. Automatically translate casual UI/UX critiques via Part 1 into concrete `design-pass` direction moves, apply Part 2's 3 extra UX guardrails alongside `gates.md`, and print a 1-line plain-English translation in your reply.

---

## 1. Automatic Plain-English -> Pro Spec Translator

| What JC says (plain English) | Pro UI/UX terms invoked | Concrete moves the agent makes |
| --- | --- | --- |
| **"Too busy" / "cluttered" / "overwhelming"** | Visual hierarchy, cognitive load, whitespace, proximity/grouping, progressive disclosure, Hick's law | Cut redundant subtitles/badges/icons (gate 34a); group related items by tighter spacing instead of extra boxes (gate 6e); hide secondary actions behind progressive disclosure; keep 1 primary CTA. |
| **"Make it cleaner" / "more polished" / "feels off"** | 4px-base tokenized spacing scale, Gestalt proximity (with nesting), alignment & optical alignment, visual rhythm, hairline borders vs shadows, type scale, cutting pass | Lock a global 4px-multiple spacing token scale (`4/8/12/16/24/32/48/64`) on OPEN passes (preserve incumbent spacing tokens on INHERIT passes unless JC approves changing the scale) and assign gaps by logical/nested relationships (`inner < outer`) before fine-tuning (gates 6e/16); align icons optically with text; replace resting shadows with 1px hairlines or subtle tone steps (gate 6h/40); tighten to <=3–4 type sizes and 2 weights (gates 11a/11aa). |
| **"My eye doesn't know where to look"** | Visual hierarchy, F/Z-pattern scanning, above the fold, weight contrast, 60-30-10 accent discipline, Von Restorff effect | Pick ONE hero focal point above the fold; keep chrome neutral (<=5% accent pixels, gate 38); place primary action at the natural scan end-point. |
| **"Looks like AI slop" / "looks generic"** | Saturated defaults, tinted neutrals, structural variety, domain-rooted palette, real product hero, action-led copy | Strip eyebrow kickers, pill-tag spam, gradient text, neon glows, nested cards, and filler copy; use a grounded palette + distinctive macrostructure; lead with real UI/data. |
| **"Feels cramped" / "walls of text"** | Measure (60–75ch), line height, vertical rhythm, gutters, content max-width, text wrap balance/pretty | Cap prose width at 60–75ch (gate 7); increase line height (1.45–1.6 body, 1.1–1.25 display); apply `text-wrap: balance` on headings and `text-wrap: pretty` on body (gate 11d); break dense specs into scannable rows. |
| **"Hard to scan numbers / tables"** | Tabular numerals, alignment, rules over zebra stripes, truncation, sticky headers, front-loading | Set `font-variant-numeric: tabular-nums` + right-align numbers (gates 11e/44); remove zebra striping; sticky table headers on long lists; front-load the distinguishing word in labels; unify number formats (gate 21e). |
| **"Feels slow" / "clunky" / "janky"** | Doherty threshold (<400ms), perceived performance, optimistic UI, skeletons, ease-out curves, interruptible motion, press feedback | Add instant optimistic updates with rollback on low-risk toggles/edits; replace full-page spinners with layout-matched skeletons; use `<300ms` ease-out transitions + `scale(0.97)` press response (gates 31a/31h); zero CLS (gate 28a). |
| **"Form is annoying" / "easy to mess up"** | Error prevention, sensible defaults, forgiving formats, inline validation, persistent labels, undo over confirm | Pre-fill sensible defaults; normalize flexible phone/date/currency input; validate on blur/submit (clear once valid, never yell while typing); keep visible labels above inputs (never placeholder-only); prefer a 10s+ Undo bar over a confirmation modal. |
| **"Hard to find things" / "I got lost"** | Information architecture, wayfinding, information scent, recognition over recall, breadcrumbs, deep linking, back behaviour | Make active nav unmistakable (neutral fill/bold, gate 43); add breadcrumbs or clear parent links; show counts/status hints on tabs; sync filters/tabs to URL params so Back preserves scroll & filter state. |
| **"Awkward on phone / mobile"** | Mobile-first, 44px touch targets, thumb zone, safe areas, responsive tables, adaptive navigation | Keep tap targets >=44×44px; place primary actions in the bottom thumb zone or sticky bar; respect `env(safe-area-inset-*)`; stack wide tables or horizontal-scroll with sticky first column; zero horizontal overflow (gates 25/25a). |
| **"Dark mode looks weird / washed out"** | Dark mode elevation, WCAG AA contrast, saturation discipline, inset highlights, dark mode parity | Use lighter neutral surface steps for elevation (not dark shadows); desaturate bright accents so they don't vibrate; add subtle 1px top inset highlight on raised dark panels; verify >=4.5:1 computed contrast in dark mode. |
| **"Looks flat" / "no craft"** | Concentric radii, layered shadows (floating only), optical sizing, microinteractions, focus rings, browser chrome theming | Match inner radius = outer radius - padding (gate 6a); soft multi-layered shadows on floating popovers/dialogs only; crisp 1-click inline done states ("Copied", check, gate 31g); theme scrollbars, selection, and focus rings (gate 33). |

---

## 2. Six Automatic Craft Guardrails (Always Applied Alongside `gates.md`)

Apply all 6 automatically whenever relevant — never wait for a complaint:
1. **Touch targets & safe areas:** On `375px`/touch, keep every interactive control >=`44×44px` hit area (padding/hit-slop counts) and respect `env(safe-area-inset-*)`.
2. **Zero CLS & perceived speed:** Lock explicit `aspect-ratio` / reserved dimensions on media, charts, and async cards; use layout-matched skeletons + progressive rendering over blocking spinners.
3. **Overflow, reveal & fallback resilience:** Give every dynamic slot (`name`, `title`, `URL`, `notes`) an explicit overflow strategy (`truncate` / `line-clamp-N` + hover/focus reveal or wrapping), clean missing-content fallbacks (e.g. initials avatar), and verify **0, 1, and 100+** items.
4. **Forgiving forms (automatic):** Persistent visible labels above inputs (never placeholder-as-label), sensible defaults, forgiving input parsing (strip spaces/dashes/symbols), inline validation on blur/submit (clear immediately once valid), and action-led errors naming the fix.
5. **Wayfinding & back-state preservation:** Keep active nav unmistakable, sync active tabs/filters/modals to URL params where practical, and preserve scroll + filters on Back.
6. **Colour-never-sole-signal & a11y craft:** Always pair colour with a word, icon, weight, or shape. Keep semantic HTML, logical Tab order, focus traps + Escape/focus-return on overlays, `aria-live="polite"` for async status, alt text, dynamic text scaling, progressive disclosure (80% common path first), and pass the squint test.

---

## 3. High-Leverage `[Pick]` Direction Words (Optional for JC)

- **Layout:** `bento grid`, `master-detail`, `dense tool register` (Linear-like) vs `spacious friendly register` (Stripe-like), `sticky bar`.
- **Type & Colour:** `editorial serif + sans`, `monospace for data/IDs`, `tinted neutrals` (warm stone / cool slate), `light-only` vs `light + dark parity`.
- **Surface & Components:** `glass / backdrop blur` (floating only), `subtle grain`, `Cmd+K palette`, `slide-over drawer`, `segmented control`, `combobox`, `stepper/wizard`.
- **UX & Nav:** `direct manipulation` (inline edit / drag-reorder), `guided FTUE empty state`, `sidebar nav` vs `top nav`, `tabs`, `faceted filters`, `thumb-zone mobile`.

---

## 4. JC's Zero-Jargon 3-Line Prompt Formula

1. **Who + Job:** *"Who uses this and what is the #1 thing they finish in 10 seconds?"*
2. **Vibe / Reference (optional):** *"Like Linear / Stripe / Apple Notes"* or a screenshot/URL.
3. **What feels off or must stand out:** Plain English (*"feels off"*, *"too cluttered"*, *"numbers hard to scan"*). Translated automatically via Part 1.
