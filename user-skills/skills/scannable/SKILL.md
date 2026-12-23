---
name: scannable
description: >-
  Reformat existing text (pasted notes, SOPs, drafts, READMEs, emails, or docs)
  to be legible and scannable using Nielsen Norman Group (NN/g) guidelines —
  format only, with a deterministic Python zero-diff check proving 0 words were
  added, removed, or paraphrased. Use when the user invokes /scannable or asks
  to make existing text scannable/legible without rewriting it.
---

# Scannable — Zero-Paraphrase NN/g Formatter

Restyle existing text for fast scanning using Nielsen Norman Group (NN/g) layout rules without altering a single word, verified by `verify_verbatim.py`.

## Modes

- **Strict (default):** Format only. **Zero words added, removed, or paraphrased.** Use only paragraph breaks, unordered bullet lists (`- `), bold scan anchors (`**...**`), italic emphasis (`*...*`), inline code backticks (`` `...` ``), blockquotes (`> `), and horizontal rules (`---`). Do not invent headings, do not add numbering (`1.`, `2.`) unless already present, and do not edit punctuation or capitalization.
- **`+headings` (opt-in only, when the user explicitly asks for headings):** Same 100% verbatim body rule, but allows inserting short, front-loaded Markdown `#` / `##` / `###` heading lines. Run the verifier with `--allow-headings` so every inserted heading is listed explicitly and body text is still verified 100% unchanged.

## NN/g Formatting Rules (Format-Only)

1. **Break walls of text:** Put 1 idea per short paragraph (2–3 lines max) separated by blank lines.
2. **Convert inline lists to bullets:** Split run-on sequences, conditions, or steps into unordered `- ` bullets while keeping every original word in order.
3. **Bold scan anchors selectively:** Bold the key action, deadline, metric, or entity in each chunk (roughly 10–20% of words — never bold full sentences).
4. **Preserve voice and exact wording:** Never swap synonyms, "clean up" grammar, reorder clauses, or drop filler words unless the user explicitly asks for a rewrite.
5. **External message drafts:** If the user asks for a pasteable Slack/email/WhatsApp/SMS draft, wrap the formatted output in a blockquote with a bare `>` between every line/bullet/paragraph (the verifier strips `>` prefixes automatically).

## Required Zero-Diff Verification

Before returning the formatted text, **always** run the local verifier and require `PASS` (exit code 0):

1. Write the exact unmodified source text to a temp file (`orig.txt`) and your formatted result to a temp file (`fmt.md`) inside your OS temp directory (never inside the user's repo).
2. Run:

```powershell
python -I "{{SKILLS_DIR}}\scannable\scripts\verify_verbatim.py" "<temp>\orig.txt" "<temp>\fmt.md"
```

Add `--allow-headings` **only** when running in `+headings` mode.

3. **If exit code is 1 (`FAIL`):** Fix every reported mismatch in `fmt.md` and re-run until exit code is `0` (`PASS`). Never ship unverified output.
4. Clean up the two temp files after `PASS`.

## Output Format

- Present the formatted text cleanly (ready to copy).
- Append a single compact verification line at the bottom, e.g.:
  `Verbatim check: PASS — 53 / 53 tokens preserved (0 added, 0 removed, 0 changed).`
  (If `+headings` was used, include the count/list of inserted headings.)
