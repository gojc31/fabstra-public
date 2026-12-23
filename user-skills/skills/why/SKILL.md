---
name: why
description: >-
  Answer "why was this built or changed this way?" from primary evidence: git
  history, commit messages, PR discussions, and project AGENTS.md / CLAUDE.md /
  ADR notes. Strictly read-only; never invents rationale. Use when the user asks
  "/why", "why is this done this way?", or before refactoring mysterious code.
---

# Why — Evidence-Backed Code & Decision Archaeology

Answer **"Why does this exist / why was it built this way?"** using real repository history and docs — never guessing or retroactively making up a reason. Strictly read-only.

## Workflow

### Step 1 — Gather primary evidence (via `fastsh` inside the repo)

Depending on whether the user named a file/line, symbol, or behavior:
1. **Git history of the lines or symbol:**
   - Line range: `git log -n 8 -L <start>,<end>:<file>`
   - Symbol / string introduction & edits: `git log -n 10 -S "<symbol>" --oneline --date=short --format="%ad %h %an %s"`
   - Full commit body for the key commits: `git show --stat <sha>`
2. **PR & issue context (if GitHub remote exists):**
   - `gh pr list --state all --search "<symbol or keyword>" --limit 5`
   - `gh pr view <num> --json title,body,comments,mergedAt`
3. **Local rules & design docs:**
   - Search `AGENTS.md`, `CLAUDE.md`, `README.md`, `REVIEW.md`, `docs/`, and `.fabstra/RUN.md` for mentions of the feature, constraint, or workaround (`rg -n "<keyword>"`).

### Step 2 — Separate verified facts from inference

- **Verified history:** Quote or summarize the actual commit message, PR discussion, or rule line with exact date, commit hash, and clickable file link.
- **Inferred rationale (only if history is silent):** Explicitly label it *"Inferred from code (no commit/PR rationale recorded)"* and explain what breaks if you remove or change it.
- **Keep-List warning:** If the code exists to protect against a past incident, client constraint, or safety rule (e.g., Windows popup guard, auth/RLS check, frozen prod pin), flag that clearly up front so nobody accidentally deletes it!

### Step 3 — Plain-English Answer

Open with a 2–4 sentence plain-English explanation of **why it's built this way** and **whether it's safe to change**, followed by compact citations (commit hash + date + file link / PR number).
