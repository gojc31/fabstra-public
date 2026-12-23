---
name: verify
description: End-to-end real-user verification for fabstra (shareable plugin repo). Run after any non-trivial change before reporting done.
---

# Verify fabstra

## Safety Boundaries
- Shareable public repo: NEVER commit personal credentials, local `C:\Users\<user>` absolute paths, client names, or private tokens.
- Never push or publish releases without the user's explicit go.

## Prerequisites & Startup
- Working directory: `<fabstra-repo-root>`
- Python 3.12 with `pytest`.

## Golden User Checks (run in order)
1. **FabStra self-check gate:**
   ```powershell
   python scripts/check-fabstra.py
   ```
   **Pass means:** prints `RESULT: PASS` with exit code `0`.
2. **Unit & contract test suite:**
   ```powershell
   python -m pytest -q
   ```
   **Pass means:** `0` failures and exit code `0`.
3. **Public-repo leak scan (no hardcoded personal paths):**
   ```powershell
   git grep -n "C:\\\\Users\\\\[^<]\|/Users/[^<]" -- skills/ scripts/ agents/ commands/
   ```
   **Pass means:** zero matches (exit code `1` from `git grep`).

## Visual / Output Evidence Required
- Report observed `check-fabstra.py` `RESULT: PASS`, `pytest -q` summary line, and zero leak-scan hits.

## Cleanup
- Leave `git status --short` clean of temporary files or cache artifacts.
