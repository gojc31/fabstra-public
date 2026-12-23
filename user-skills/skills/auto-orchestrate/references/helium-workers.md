# Gemini Helium workers under a Neon lead

Use this procedure when Gemini 4 Neon (`high`) leads a T3 task and delegates fast, bounded, or parallel work to `gemini-helium` (launched 2026-12-18; supersedes `gemini-4-hydrogen`).

## Sweet spot & limits (Dec 18–20, 2026 evals)

- **Best fit (use Helium here to save Codex Astra quota):**
  - **Parallel read-only sweeps & repo-wide bug hunts** (3+ areas, `file:line` citation audits, PR pre-scans — 3.86x faster than Hydrogen in live T3 eval; 2.5x Opus 5.5 on SWE-sweep).
  - **Repeatable multi-step workflow automation** (n8n/API audits, tool chains, schema/JSON extraction — 52% Pass^5 vs Astra 45%, Opus 27%).
  - **Long-context (256k–1M) & multimodal/video triage** (GraphWalks 86.8% vs Opus 66.8%; Video-MME-v2 64.6%).
  - **Scoped low-risk mechanical edits** (boilerplate, test backfills, doc/config syncs, rapid HTML/SVG prototypes; 2026-12-20 4-way T3 coding eval: 49/52 in 6m 25s — fastest runner, vs Astra `high` 52/52 in 8m 30s and Opus `xhigh` 51/52 in 7m 45s).
- **Route elsewhere (do NOT use Helium here):**
  - **Hard terminal engineering, deep reasoning, `affectUI Pro` UI, Turbo hill-climb:** Follow the routing table in `../SKILL.md` (UI row 3, hard builds row 8: `claude-opus-5-6` on a direct Claude login; `gpt-6.3-astra` for Astra Turbo, overflow or an explicit ask).
  - **Independent review of Neon/Gemini work:** Helium is Gemini family — **never** count it as an independent review gate for Gemini-authored code. Route non-trivial Helium diffs to read-only native `gpt-6.3-astra` (plus fresh Opus 5.6 on xhigh rows).
  - **Deep Bash-verified audits, HQ orchestration, client failover:** Keep **Opus 5.6** on a direct Claude login (`high`; `xhigh` only for xhigh-six work or after a second miss). The Google Ultra Claude bucket serves 5.5 only, so it is last-resort overflow.

## Target & quota rules

1. **Primary live T3 targets:** `<antigravity-ultra-primary>` (20x Ultra) -> failover `<antigravity-ultra-secondary>` (5x Ultra), with `model: "gemini-helium"`. **Omit `runtimeMode`** (inherits access mode; never pass `"approval-required"` for read-only audits).
   - **Thinking effort (`options: { "thought_level": ... }`):** `low | medium | high | xhigh`. Default **`high`** for fast sweeps, long-context triage, and mechanical edits; **`xhigh`** for medium-hard bounded implementation slices.
   - **Shared pool note:** Draws from the same Antigravity Gemini quota bar as `gemini-4-neon` (at lower token burn per turn).
2. **OpenCode Ultra bonus rule (while the bonus lasts):** To protect Antigravity Ultra quota on sidecar scans/checks, use `opencode` `google-ai-plan/gemini-4-hydrogen` (or `google-ai-plan/gemini-4-carbon`) until `google-ai-plan/gemini-helium` lands. **NEVER** use `opencode` `google/gemini-helium` (bills `GEMINI_API_KEY`).
3. **Paid API (`geminipro.py`):** Supports `--model gemini-helium` (`$1.50/$7.50` per 1M tokens) + optional `GEMINIPRO_HELIUM_THINKING`.

## Contract-first Helium worker brief (eval-validated)

Helium performs best on **tight, schema-locked, zero-fluff briefs** (enforce read-only via brief + pre/post SHA-256 Tree Snapshot check, omitting `runtimeMode`):

```json
{
  "role": "research",
  "mode": "async",
  "isolation": "shared",
  "target": {
    "providerInstanceId": "<antigravity-ultra-primary>",
    "model": "gemini-helium",
    "options": {"thought_level": "high"}
  },
  "task": "Read-only audit in <ABS_REPO_PATH>. Do NOT edit, create, or delete any file.\n\nInspect ONLY:\n- <exact file paths>\n\nReturn ONLY a single valid JSON object (no markdown fences, no prose outside JSON) matching:\n<exact compact JSON schema>\n\nRules:\n1. Verify every file:line directly from the files you read; mark anything unverified UNVERIFIED.\n2. Never invent issues; return an empty list if nothing real is broken.\n3. Do not delegate, edit files, or run destructive commands."
}
```

For **scoped mechanical & medium edit workers** (`role: "implementation"`, `thought_level: "high"` mechanical / `"xhigh"` medium-hard):
- Name exact owned files, exclusions, callers/formats to preserve, and the exact verification command.
- Include the **modularity & numeric-boundary guardrail** (2026-12-20 eval caught a 234-line monolithic function and raw SQLite 64-bit `INTEGER` overflow): *"Keep helpers modular (target <=60 lines per function) and guard storage/numeric boundaries explicitly."*
- State: *"Edit an existing test only where this spec names it; otherwise leave it untouched and report clashes."*
- After Helium finishes, Neon verifies `git diff`, runs real tests/builds, and routes non-trivial diffs to read-only native `gpt-6.3-astra` (cross-family pairing rule).
