---
name: ab-vote
description: >-
  Generate 2+ unlabeled versions of a visual, UI, doc, prompt, code output, or
  eval and launch a tiny local blind side-by-side voting app (Option A vs B,
  quick feedback tags, comment box) that saves structured votes to votes.json
  for personal RLHF iteration. Use when the user asks to compare versions, pick
  between designs/prompts/outputs side-by-side, run a blind vote, or avoid
  vague "make it better" loops.
---

# Blind A/B Vote (`ab-vote`)

Replace multi-turn *"make it better"* loops with one round of high-signal human preference voting. Generate 2+ distinct variants, hide their labels behind blind **Option A / Option B**, collect the user's votes + quick tags + notes in a local app, and feed `votes.json` straight back into the prompt, UI, or skill.

## Trigger Rules (On-Demand & Batch-Only)

Use `ab-vote` **only** when side-by-side blind voting clearly saves time:
1. **Explicit comparison asks:** The user asks to compare versions, see options side-by-side, or run a blind vote.
2. **Batch visual or eval picking:** Comparing **3+ generated images/visuals**, or grading **2+ client agent prompts** across multiple real test cases.

**Skip `ab-vote`** on routine single-page UI builds, bug fixes, backend/API code, factual Q&A, small edits, or reference-match builds. Never auto-pop a separate voting tab for everyday work.

## When to use

- Comparing **2–5 visual, UI, or landing-page directions** (screenshots, generated images, or self-contained HTML previews).
- Comparing **prompts, copy, reports, code approaches, or eval outputs** side-by-side.
- Tuning a skill or agent workflow across multiple test cases (Philipp Schmid's "personal RLHF" loop).

## Workflow

### 1. Produce 2+ distinct variants
- Generate variants using genuinely different approaches (not minor wording tweaks).
- Save any image or HTML assets inside the task's scratch folder (never directly under `$HOME`).
- Build a JSON manifest (`manifest.json`) listing pairwise comparisons:

```json
{
  "title": "Hero Section Direction",
  "default_tags": [
    "Better layout",
    "Less clutter / slop",
    "Crisper text & data",
    "Stronger direction",
    "Wrong number / typo",
    "Label overlap / clip",
    "Low contrast"
  ],
  "pairs": [
    {
      "id": "pair-01",
      "title": "Landing hero",
      "subtitle": "Desktop 1440px",
      "kind": "image",
      "a": { "variant": "editorial-minimal", "src": "a.png" },
      "b": { "variant": "bold-dark-grid", "src": "b.png" }
    }
  ]
}
```

Supported `kind` values:
- `"image"` — `src` is a relative path (resolved from manifest folder) or absolute file path.
- `"html"` — `src` (file path) or inline `content` rendered inside a sandboxed `<iframe>`.
- `"text"` or `"code"` — inline `content` (or `src` file path) displayed side-by-side with monospace/clean wrapping.

Optional per-pair `"tags"` overrides `default_tags`. By default the server **blind-shuffles** which variant appears as Option A vs Option B per pair (seeded for stability) and records both the blind choice and the true `winner_variant` in `votes.json`. Pass `--no-shuffle` only if order must stay fixed.

### 2. Launch the local voting app

```powershell
python -I "{{SKILLS_DIR}}\ab-vote\scripts\ab_vote_server.py" --manifest "<scratch>/manifest.json" --out "<scratch>/votes.json" --done-file "<scratch>/votes.done" --port 0
```

- The server binds `127.0.0.1`, prints `READY http://127.0.0.1:<port>`, and persists every vote immediately to `--out`.
- Give the user the clickable `http://127.0.0.1:<port>` URL. When they click **Finish & Send Votes** (or replies in chat), `--done-file` is written and the server shuts down cleanly.
- Keyboard shortcuts in the UI: `1` (Option A wins), `2` (Option B wins), `T` (Tie), `B` (Both weak), `S` (Skip), `←`/`→` (navigate), click any image to zoom.

### 3. Apply the preference signal
- Read `<scratch>/votes.json` once the user finishes.
- Summarize the unblinded tally (wins by variant, top tags, and notes) in plain English.
- Update the winning prompt, UI, or skill directly from the concrete tags and comments—then stop the server cleanly.

## Guardrails
- Keep everything strictly local (`127.0.0.1`); never expose the server on `0.0.0.0`.
- When spawning from Node/Python helpers on Windows, follow the no-popup rule (`windowsHide: true` / `CREATE_NO_WINDOW`).
- Keep `votes.json` and scratch artifacts inside the project/session scratch directory, not tracked repo roots.
