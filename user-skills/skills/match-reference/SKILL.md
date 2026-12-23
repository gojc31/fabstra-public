---
name: match-reference
description: >-
  Iteratively build or repair a UI surface to match an authoritative visual
  reference (screenshot, Figma export, or live page URL) using deterministic
  captures, a 3-panel side-by-side diff image (Reference | Build | Diff), and
  a ranked top-down fix loop. Use when the user pastes a screenshot or link and says
  "match this", "make it look like this", "replicate this layout", or asks to
  compare a build side-by-side against a target image.
user-invocable: true
argument-hint: "[reference-image-or-url] [target-route-or-component]"
---

# Match Reference (`match-reference`)

Close the gap between a visual target and your live UI through real side-by-side visual diffs—never guesswork or self-graded checklists.

## Choose Your Track First

1. **affectUI exception (check first):** If the reference is an `affectUI` component or screen, **stop**—never rebuild `affectUI` from a screenshot. Install it from code via `design-pass` (`{{SKILLS_DIR}}\design-pass\references\affectui.md`).
2. **Quick Match (existing surface, single component, or targeted repair):** Stay right here and run the Capture -> Compare -> Fix loop below.
3. **Full Reference Rebuild (new page/screen, multi-section REA rebuild, or brand-substituted layout clone):** Load `{{SKILLS_DIR}}\design-pass\SKILL.md` and `{{SKILLS_DIR}}\design-pass\references\reference-builds.md` first so the run keeps the full **Evidence Ledger** (`Observed` / `Inferred` / `Substituted`), **Authority Order**, **Rights/Substitution rules**, and closing **Verdict** (`READY` / `READY WITH SUBSTITUTIONS` / `NOT READY` / `UNVERIFIED`). Use this skill's side-by-side diff script for every compare pass.

## Rights & Authority Rules

- **User instructions win first**, then user-supplied assets/copy, then the reference pixels, then project tokens.
- **No unauthorized brand copying:** Keep layout, rhythm, and hierarchy, but substitute third-party logos, trademarks, and proprietary copy unless the user owns or authorized them. Mark intentional replacements as `Substituted` and never claim "pixel-perfect" when substitutions exist.
- **No reference yet?** If the user asked to match a style without giving an image, ask for one screenshot/URL (or pick one approved exemplar first) before building.

## The Side-by-Side Loop

### 1. Inspect the reference at full detail
- Read the reference PNG/JPG via `read_file`. If the reference is a live public URL and browser capture is needed, open it in a fresh tab with `browser-harness` (`new_tab` / `own_tab`, never `goto_url`, stop on login wall exit 3 or blocked host exit 4) and save the reference screenshot into the session **scratch** directory.
- Note the reference's **exact pixel width x height**, theme (light/dark), and visible state. Write `unknown` for anything cropped out.

### 2. Build or edit the target
- **Frontend build seat split:** Delegate non-trivial UI/frontend builds to **GPT-6.3 Astra** (`high`, authorized native Codex instance after `codex-helper-quota.py`; opt-in `persistent` on own repos only). Keep tiny CSS/layout tweaks in **Neon (`high`)**.
- Pass exact reference dimensions, observed tokens/hierarchy, and any `Substituted` items in the brief.

### 3. Capture the live build deterministically
- Capture the local app in the session **scratch** folder using `browser-harness` (`new_tab` + `capture_screenshot`—never Playwright/Puppeteer; or T3 `preview_*` when the user explicitly asked for preview browser work).
- Match the reference's exact **viewport width, height, DPR, 100% zoom, theme, and scroll position**, and wait for `document.fonts.ready` + real data load (no blind sleeps).

### 4. Generate the 3-panel visual diff & inspect it yourself
Run the bundled local script to produce a labeled **`REFERENCE | BUILD | DIFF`** composite PNG plus band-by-band mismatch telemetry:

```powershell
& "python" -I "$HOME\.agents\skills\match-reference\scripts\compare_images.py" --ref "<scratch>/ref.png" --build "<scratch>/build_pass1.png" --out "<scratch>/diff_pass1.png"
```

- **Zero-trust visual QA:** Open `<scratch>/diff_pass1.png` with `read_file` yourself. Never trust a subagent's self-reported match score without inspecting the composite PNG.
- Treat raw pixel % as a directional hint only (font hinting/antialiasing varies). Focus on **coherent visual shapes, alignment edges, and mismatch bands**.

### 5. List differences & fix top-down (largest cause first)
Always list every visible mismatch before editing, and fix in **strict top-down priority order** (fixing #2 often eliminates ten lower-level mismatches automatically):

1. **Setup:** Wrong route, theme, viewport/DPR, state, or missing data.
2. **Shell & Geometry:** Section order, container width, overall height, header/sidebar framing.
3. **Grid & Alignment:** Column counts, alignment edges, overlaps, sticky offsets.
4. **Typography:** Real font family/weight, size scale, line-height, tracking, line wrapping.
5. **Media:** Image aspect ratios, crops, focal points, masks.
6. **Spacing Rhythm:** Section gaps, card padding, vertical cadence.
7. **Surfaces & Color:** Background tones, borders, border-radii, shadows, contrast (>= 4.5:1 text).
8. **Micro-details:** Icons, dividers, badges, interactive hover/focus states.

### 6. Re-capture and repeat
- Re-capture under identical viewport/DPR settings and run `compare_images.py` as `diff_pass2.png`, `diff_pass3.png`, etc.
- **Minimum passes:** At least **2 passes** on any non-trivial rebuild.
- **Stop rule:** Stop when an ordinary viewer sees no material mismatch (excluding documented `Substituted` brand/copy items). If material mismatches survive **round 3** on the same surface, pause, show the user the latest 3-panel composite, and ask before continuing (or offer `/zoom-out`).
- **Anti-cheat lock:** Never hide mismatches using global `overflow: hidden`, screenshot overlays, hardcoded absolute pixel hacks that break responsive layouts, or silent scope cuts.

## Showing Results to the user

- Embed or link the final 3-panel diff PNG (`<scratch>/diff_passN.png`) or render a clean before/after comparison when helpful.
- Close with one plain verdict line:
  - **READY** — no material mismatch remains.
  - **READY WITH SUBSTITUTIONS** — matches layout/rhythm; list every intentional brand/copy/asset substitution.
  - **NOT READY** — name the remaining visible mismatch and next move.
  - **UNVERIFIED** — live browser capture could not run; never claim an exact match.
