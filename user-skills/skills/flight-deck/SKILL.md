---
name: flight-deck
description: >-
  Lean T3-native Fleet Flight Deck and compaction-proof live state for Neon orchestrator threads.
  Use when the user asks for "flight deck", "status across threads", "check my threads", "are threads
  overlapping?", or "what needs my call?", and to maintain a tiny overwritten-in-place Live State
  header in .fabstra/RUN.md during multi-wave or long-horizon Neon runs. Never adds root STATUS.md
  files and never runs on short 1-3 turn chats.
---

# Flight Deck (Neon + T3 Code)

Two lean modes. Zero token tax on routine 1–3 turn chats. Never create a competing root `STATUS.md` (which collides with `handbook-eval.py`).

## Mode 1: Fleet Flight Deck (on demand)

Use when the user asks for status across threads, pending decisions, or overlap checks.

1. **Snapshot live fleet (2 cheap calls):**
   - `t3_project_list(limit=50)` to map `projectId` -> project name.
   - `t3_thread_list(allProjects=true, settled=false, includeSubagents=true, limit=40)` (skip `snoozed: true`).
2. **Read latest state only (bounded):**
   - For active (`running` / `waiting`) and recently completed (`<= 24h`) top-level threads, call `t3_thread_read(limit=2, maxCharsPerItem=800)` in parallel. Never read full transcripts.
   - If a thread's repo has `.fabstra/RUN.md` with a `## Flight Deck` header, read the top 25 lines to extract `Owned paths` and flag any cross-thread path/resource overlap (same repo, branch, `codex` worker pool, or `AgentCPU` queue).
3. **Render the live visual card (`html_preview` -> inspect PNG -> `html_render`):**
   - Follow T3 `html_render` rules strictly: theme CSS variables (`--background`, `--foreground`, `--muted`, `--card`, `--border`, `--success`, `--warning`, `--info`, `--destructive`, `--radius`, `--font-sans`, `--font-mono`), no outer page background, no outer border/card/padding, fluid width (728px desktop + 360px mobile safe), height driven by content.
   - Organize top-down for 3-second scanning:
     1. **KPI strip:** `Needs the user`, `Running Now`, `Waiting on Workers/CI`, `Ready to Settle`.
     2. **Needs Your Call / Ready to Act:** pending approvals, external blockers, completed threads ready for next step or settle.
     3. **In Flight (Running & Waiting):** grouped with project pill, thread title, active child workers / PR watches, and any **Overlap / Contention** pill (e.g., shared repo or `AgentCPU` queue).
     4. **Older / Idle Open:** compact 1-line summary count so stale threads never clutter the board.
4. **Clickable jump list below the card:**
   - HTML cards cannot launch `t3-thread://` URIs directly, so always print a tight markdown list beneath `html_render` using each thread's verbatim `link` field, grouped into **Needs your call / Ready** and **In flight**.

## Mode 2: Compaction-proof Live State (multi-wave Neon threads only)

Use **only** on multi-wave builds, `>= 2` parallel delegates, or threads spanning `> 3` milestones. Skip on short chats.

1. **Overwrite in place** a fixed header at the top of `.fabstra/RUN.md` (or `<scratch>/FLIGHT-DECK.md` if outside a repo) after every milestone or delegate dispatch:

```markdown
## Flight Deck (Live State — overwritten in place)
- **Updated:** YYYY-MM-DD HH:MM local
- **Goal / Milestone:** <1 line>
- **Running now:** <active delegates, PR watches, background PIDs, or None>
- **Owned paths (no overlap):** <exact files, dirs, worktrees, or branches>
- **Needs the user:** <specific decision/approval needed, or None>
- **Unshipped / held:** <uncommitted changes, unpushed branches, or None>
```

2. **Append-only decision log** directly below it (1 line per key decision or dead end):

```markdown
## Decisions & Dead Ends (append-only)
- YYYY-MM-DD HH:MM — <decision or rejected path + 1-line reason>
```

3. **On compaction or resume:** Read the top 30 lines of `.fabstra/RUN.md` (or `FLIGHT-DECK.md`) first before taking any action so active workers, owned paths, and pending approvals are never forgotten or re-run.
