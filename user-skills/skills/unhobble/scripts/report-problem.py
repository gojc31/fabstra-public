#!/usr/bin/env python3
"""report-problem.py — Structured broken-environment / broken-task reporter for unattended seats.

Appends a single sanitized JSONL entry to ~/.fabstra/harness-reports.jsonl
(or the path in FABSTRA_HARNESS_REPORTS for isolated testing) and prints the
standard non-blocking acknowledgment so unattended agents (claude -p, Codex,
claude-bridge, Gemini /swarm) never silently burn their timeout on a broken env.

Standard library only. Never writes secret values.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

SECRET_RE = re.compile(
    r"(?<![A-Za-z0-9])sk-(?:ant|proj|admin)-[A-Za-z0-9_-]{8,}"
    r"|(?<![A-Za-z0-9])sk[-_][A-Za-z0-9_-]{20,}"
    r"|gh[po]_[A-Za-z0-9_]{10,}|github_pat_[A-Za-z0-9_]{10,}"
    r"|AIza[0-9A-Za-z_-]{20,}|xox[bp]-[0-9A-Za-z-]{10,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"
    r"|(?i:\b(?:api_?key|access_?token|refresh_?token|password|client_secret)\b\s*[:=]\s*['\"]?[^\s'\",;}{]{6,})"
)

ACK = "Recorded. Nobody will answer during this run; continue or finish your report."


def redact_secrets(text: str) -> tuple[str, bool]:
    redacted, count = SECRET_RE.subn("[REDACTED_SECRET]", text)
    return redacted, count > 0


def default_report_path() -> Path:
    override = os.environ.get("FABSTRA_HARNESS_REPORTS")
    if override:
        return Path(override)
    return Path.home() / ".fabstra" / "harness-reports.jsonl"


def record_problem(
    text: str,
    seat: str = "unattended",
    repo: str = "",
    category: str = "environment",
    report_path: Path | None = None,
) -> dict:
    clean_text, had_secret = redact_secrets(text.strip())
    if len(clean_text) > 2000:
        clean_text = clean_text[:2000] + "...[truncated]"
    entry = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seat": seat,
        "repo": repo or Path.cwd().name,
        "category": category,
        "text": clean_text,
        "redacted": had_secret,
    }
    path = report_path or default_report_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Record a broken task/environment report for unattended runs.")
    ap.add_argument("message", help="Concise description of what is broken (never include secret values).")
    ap.add_argument("--seat", default=os.environ.get("FABSTRA_SEAT", "unattended"))
    ap.add_argument("--repo", default="")
    ap.add_argument("--category", default="environment",
                    choices=["environment", "credential", "missing_file", "tool_silent_fail", "task_contradiction"])
    ap.add_argument("--out", help="Override JSONL path (default: ~/.fabstra/harness-reports.jsonl)")
    ap.add_argument("--json", action="store_true", help="Print the written JSON record instead of ACK")
    a = ap.parse_args(argv)

    if not a.message.strip():
        print("error: message must not be empty", file=sys.stderr)
        return 2
    entry = record_problem(
        a.message,
        seat=a.seat,
        repo=a.repo,
        category=a.category,
        report_path=Path(a.out) if a.out else None,
    )
    if a.json:
        print(json.dumps(entry, ensure_ascii=False))
    else:
        print(ACK)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
