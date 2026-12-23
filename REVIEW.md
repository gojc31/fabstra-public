# Code Review Guidelines (`fabstra`)

This repository is the shared, scrubbed `fabstra` / `model-router` plugin mirror (skills, Claude/Codex seats, routing/privacy scripts, browser-kit, and installers).

**Diff-only scope rule:** Only flag bugs, regressions, or policy violations **introduced by lines added or changed in this PR/diff**. Never flag pre-existing missing features, pre-existing flaws in untouched code, or features that did not exist yet at the base commit.
**Evidence & nit cap:** Cite exact `file:line` for every defect or behavior claim. Cap minor nits at 5 per review.

## Always Flag (High Severity)

### 1. Public-Mirror Privacy, Secrets & Redaction
- **No leaked client, account, or subscription data in added/edited lines:** Flag as **high severity** any newly added or edited line introducing a client name, email address, personal/client account handle (e.g., `gojc31`, client/person codex home names), local user path (e.g., `C:\Users\<name>`), personal subscription/renewal/expiry date or plan duration (e.g., `renewed ... on <date>`, `through <expiry>`, `for 4 years`), API key, cookie, or auth token — even if earlier untouched lines in the file still contain them. *(The fork author's initials `JC` and the published repository/marketplace slugs `gojc31/fabstra-public` and `model-router@gojc31` are allowed on their own, but `JC` never exempts a personal subscription/renewal/expiry date, duration, or account detail attached to it.)*
- **No secret leakage in script output (`scripts/t3-pick-login.py`, `scripts/fabstra-review-round.py`, `scripts/jev_privacy.py`):**
  - `t3-pick-login.py` must remain strictly read-only (no network calls, no subprocesses) and must never print tokens, emails, spend/cap numbers, or raw values read from credentials, settings, or usage files — only instance IDs, field/file/variable names, and fixed error text.
  - `fabstra-review-round.py` must redact proxy keys and `sk-*` keys in every printed or written output, including `argparse` errors and `.out` files.
  - `jev_privacy.py` must fail closed (`PolicyUnavailable`) when `jev-skip-dirs.txt` is unreadable, use linear-time regexes (no backtracking DoS), and **bump its sanitizer version constant** whenever redaction patterns, span logic, or scan ceilings change so cached output is invalidated.

### 2. Routing, Billing, Auth & Opt-In Guardrails
- **Never route a Claude subscription login through a third-party proxy:** Flow is strictly one-directional (Claude Code runs on its direct login and reaches out to other models).
- **Opt-in gates & session-cookie isolation in wrappers (`scripts/geminipro.py`, `scripts/astrapro.py`):**
  - Flag as **high severity** when an env-var opt-in gate (e.g., `GEMINIPRO_NEON_APP`) checks only the raw input name and fails to re-check after resolving model/app aliases to the restricted target model.
  - Flag as **high severity** when primary auth cookies/credentials (e.g., `__Secure-1PSID`, `__Secure-1PSIDTS`) are not excluded from an `extra` cookie map, or when duplicate session cookies are selected nondeterministically (e.g., `setdefault` depending on browser return order) instead of deterministic path/domain ranking.
- **Safe overflow & fail-closed probes (`scripts/t3-pick-login.py`):** Built-in `claudeAgent` is never an overflow candidate. Team seat spend checks must stay exact (`Decimal`, `< 9/10` of cap — no float rounding). Any probe error other than `FileNotFoundError` or `NotADirectoryError` must fail closed.
- **Retired `8317` proxy:** Flag any `8317` reference added to `skills/`, `commands/`, or `agents/` outside `references/archive/`, `agents/archive/`, or a `## Old patterns` section. `fabstra-review-round.py` must never start `8317` or stop `8319`.
- **Effort-suffixed API seat IDs (`8319`):** `fabstra-review-round.py` must pass `<model>-<effort>` on `8319` (never bare model IDs that silently fall back to default `medium` effort).
- **Advisor ownership (`skills/fabstra/references/advisor.md`, `scripts/advisor-state.py`):** Only the run that wrote `advisorModel` (`advisor-wrote=`) may switch it off, ownership must be re-checked (`equals the run's model`) before every off, and nothing may re-enable it after `advisor-phase=post-build`.

### 3. Skill Byte Caps & Contract Checks (`skills/fabstra/`, `agents/`, `commands/`)
- **Verify actual UTF-8 byte size when skill files change:** Whenever a diff edits `skills/fabstra/SKILL.md` (cap **6,800 bytes**), `skills/fabstra/references/lead-mode.md` (cap **20,480 bytes**), or alias `SKILL.md` files (cap **600 bytes**) — and `scripts/check-fabstra.py` at the commit enforces that cap — **measure the file's exact UTF-8 byte length** (or run `python scripts/check-fabstra.py`) and flag any cap exceedance or `check-fabstra.py` failure as **high severity**.
- **Plain-integer frontmatter caps:** Agent frontmatter numeric caps (e.g., `autoCompactWindow: 400000`, `maxTurns: 400` in `agents/builder.md`) must be plain integers — flag shorthands like `400k` (parsed as `400`).
- **No retired agents or terms:** Do not reintroduce retired agent files (`builder-low.md`, `builder-medium.md`, `builder-high.md`, `reviewer-xhigh.md`) or retired terms (`Fable 5.1`, `fable5-mode`, `opus-tier`, `arm=`, `eligible=`) outside `## Old patterns` / `archive/` when the base commit already treats them as retired.

### 4. Windows Subprocess & Shell Compatibility
- **No Windows terminal popups:** Python `subprocess` launches must pass `creationflags=subprocess.CREATE_NO_WINDOW` on Windows (never `CREATE_NEW_CONSOLE` or `DETACHED_PROCESS`). Node `child_process` calls must set `windowsHide: true` and `detached: process.platform !== "win32"`.
- **Windows PowerShell 5.1 compatibility:** Every `.ps1` script under `scripts/` must run on Windows PowerShell 5.1 — flag PS7-only syntax (`&&`, `||`, `??`, ternary `?:`, `ForEach-Object -Parallel`).

### 5. Browser-Kit Fail-Closed Boundaries (`browser-kit/`)
- **Exit 3 (auth wall) and Exit 4 (blocked host / private IP) are hard stops:** Flag any retry loop, fallback transport, or catch-all handler that bypasses exit 3 or exit 4.
- **`blocked-hosts.txt` stays generic:** Flag personal or client-specific domains committed into the shared template.

### 6. Facades, Swallowed Errors & Weakened Tests
- Flag silent `except: pass` / swallowed subprocess failures that report success, hardcoded stub outputs replacing real checks, or edits to existing tests under `tests/` that weaken/remove assertions without an explicit contract change.

## Check When Touched (Targeted Rules)

- **`scripts/install-user-skills.ps1` & `scripts/install-user-skills.sh`:**
  - Flag regressions to existing `.ps1`/`.sh` parity, backup-before-overwrite safety, `{{SKILLS_DIR}}` expansion, or existing `~/.fabstra-local` override / skip-file handling (only when the feature already exists in the base commit).
- **`t3-code/`:**
  - Verify scrubbed templates (`t3-code/neon-AGENTS.template.md`, `t3-code/client-settings.template.json`) contain zero machine-specific or client-specific paths.
- **`scripts/*.py`:**
  - Keep core scripts (`check-fabstra.py`, `t3-pick-login.py`, `fabstra-review-round.py`, `jev_privacy.py`) Python standard-library-only; flag accidental third-party imports.

## Do Not Flag (Noise Control)

- **Pre-existing issues outside the diff:** Never flag missing features, stale docs, or bugs that already existed before this change and were not introduced or worsened by it.
- **Archived history:** Old ports (`8317`), retired model names, or superseded patterns inside `archive/`, `references/archive/`, `agents/archive/`, or under an explicit `## Old patterns` heading are intentional.
- **Documentation & metadata churn:** Skip dated docstring changelog entries (e.g., `check-fabstra.py` header notes), `user-skills/MANIFEST.txt` file-count/date refreshes, minor prose wording preferences, or refactoring untouched files.
- **Standard-library verbosity:** Do not suggest replacing stdlib helpers in `scripts/*.py` with third-party packages (`requests`, `pydantic`, etc.).
