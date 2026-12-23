#!/usr/bin/env python3
"""recall_scan.py — Fast, read-only 'where did I leave off?' scanner for local workspaces."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SECRET_PATTERNS = [
    re.compile(r"(sk-[A-Za-z0-9_-]{16,})"),
    re.compile(r"(AIza[0-9A-Za-z_-]{20,})"),
    re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,})"),
    re.compile(r"(Bearer\s+[A-Za-z0-9._-]{16,})", re.IGNORECASE),
    re.compile(r"((?:api[_-]?key|token|secret|password)\s*[:=]\s*['\"]?)([^'\"\s]{8,})", re.IGNORECASE),
]


def redact(text: str) -> str:
    out = text
    for pat in SECRET_PATTERNS:
        out = pat.sub(lambda m: (m.group(1) + "[REDACTED]") if m.lastindex and m.lastindex > 1 else "[REDACTED]", out)
    return out


def run_git(repo: Path, args: list[str]) -> str:
    kwargs = {"cwd": str(repo), "capture_output": True, "text": True, "timeout": 5}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    try:
        res = subprocess.run(["git", *args], **kwargs)
        return res.stdout.strip() if res.returncode == 0 else ""
    except Exception:
        return ""


def find_git_repos(target: Path, max_depth: int = 2) -> list[Path]:
    repos = []
    if (target / ".git").exists():
        repos.append(target)
    if max_depth <= 0 or not target.is_dir():
        return repos
    try:
        for child in sorted(target.iterdir()):
            if not child.is_dir() or child.name.startswith(".") or child.name in ("node_modules", ".venv", "venv", "dist", "target"):
                continue
            if (child / ".git").exists():
                repos.append(child)
            elif max_depth >= 2:
                for grand in sorted(child.iterdir()):
                    if grand.is_dir() and (grand / ".git").exists():
                        repos.append(grand)
    except OSError:
        pass
    return repos[:12]


def find_handoffs(target: Path) -> list[Path]:
    hits = []
    candidates = [
        target / ".fabstra" / "RUN.md",
        target / "RUN.md",
        target / "HANDOFF.md",
    ]
    for p in candidates:
        if p.is_file():
            hits.append(p)
    try:
        for child in target.iterdir():
            if child.is_dir() and not child.name.startswith("."):
                run_md = child / ".fabstra" / "RUN.md"
                if run_md.is_file():
                    hits.append(run_md)
    except OSError:
        pass
    return hits[:6]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def scan_claude_sessions(target: Path, cutoff_ts: float, max_items: int) -> list[tuple[float, str, str]]:
    projects_dir = Path.home() / ".claude" / "projects"
    if not projects_dir.is_dir():
        return []
    needle = target.name.lower()
    needle_slug = _slug(target.name)
    results = []
    for proj in projects_dir.iterdir():
        if not proj.is_dir():
            continue
        pname = proj.name.lower()
        if target != Path.home() and needle not in pname and (not needle_slug or needle_slug not in _slug(proj.name)):
            continue
        for jf in proj.glob("*.jsonl"):
            try:
                st = jf.stat()
                if st.st_mtime < cutoff_ts:
                    continue
                last_user = ""
                with jf.open("r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if '"type":"user"' not in line and '"type": "user"' not in line:
                            continue
                        try:
                            obj = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        msg = obj.get("message") or {}
                        content = msg.get("content")
                        if isinstance(content, str) and content.strip():
                            last_user = content.strip()
                        elif isinstance(content, list):
                            texts = [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
                            joined = " ".join(t.strip() for t in texts if t.strip())
                            if joined:
                                last_user = joined
                if last_user:
                    snippet = redact(re.sub(r"\s+", " ", last_user))[:180]
                    results.append((st.st_mtime, f"Claude ({proj.name})", snippet))
            except OSError:
                continue
    results.sort(key=lambda x: x[0], reverse=True)
    return results[:max_items]


def extract_clean_user_prompt(raw: str) -> str:
    # Unescape common JSON string escapes when regex-matched from raw JSONL lines
    text = raw.replace("\\n", "\n").replace("\\t", " ").replace('\\"', '"')
    # Strip <t3_code_instructions>...</t3_code_instructions> wrapper if present
    text = re.sub(r"<t3_code_instructions>.*?</t3_code_instructions>", "", text, flags=re.IGNORECASE | re.DOTALL)
    # Prefer inner lowercase <user_request>...</user_request> if present
    inner = re.findall(r"<user_request>(.*?)</user_request>", text, flags=re.DOTALL)
    if inner:
        text = inner[-1]
    text = re.sub(r"<runtime_info>.*?</runtime_info>", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<workspace_folders>.*?</workspace_folders>", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"\s+", " ", text).strip()
    if not text or text.startswith("Delegated task ") or text.startswith("<t3_code_instructions>"):
        return ""
    return redact(text)[:180]


def scan_agy_sessions(target: Path, cutoff_ts: float, max_items: int) -> list[tuple[float, str, str]]:
    root = Path.home() / ".t3" / "userdata" / "providers" / "antigravity"
    if not root.is_dir():
        return []
    needle = target.name.lower()
    # Pre-sort newest transcripts first and cap scan to 40 newest so it stays <1s
    candidates: list[tuple[float, Path, str]] = []
    for log in root.glob("*/antigravity-acp/brain/*/.system_generated/logs/transcript.jsonl"):
        try:
            st = log.stat()
            if st.st_mtime >= cutoff_ts:
                candidates.append((st.st_mtime, log, log.parents[2].name))
        except OSError:
            continue
    candidates.sort(key=lambda x: x[0], reverse=True)

    results = []
    for mtime, log, brain_id in candidates[:40]:
        try:
            # Read tail up to 512 KiB so giant multi-MB logs stay instant
            size = log.stat().st_size
            with log.open("rb") as fb:
                if size > 524288:
                    fb.seek(size - 524288)
                chunk = fb.read().decode("utf-8", errors="ignore")
            if target != Path.home() and needle not in chunk.lower():
                continue
            matches = []
            for line in chunk.splitlines():
                if "<user_request>" not in line or '"user_input"' not in line.lower() and '"role":"user"' not in line.lower() and '"user"' not in line.lower():
                    continue
                if "edit_file" in line or "write_file" in line or "tool_call" in line:
                    continue
                for m in re.findall(r"<user_request>(.*?)</user_request>", line, flags=re.DOTALL):
                    cand = extract_clean_user_prompt(m)
                    if cand:
                        matches.append(cand)
            last_clean = matches[-1] if matches else ""
            if last_clean:
                results.append((mtime, f"Antigravity ({brain_id[:8]})", last_clean))
                if len(results) >= max_items:
                    break
        except OSError:
            continue
    return results


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("target", nargs="?", default=os.getcwd())
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--max-items", type=int, default=10)
    args = ap.parse_args()

    target = Path(args.target).resolve()
    cutoff_ts = time.time() - args.days * 86400
    print(f"# Recall Scan: {target} (last {args.days} days)\n")

    handoffs = find_handoffs(target)
    if handoffs:
        print("## Active Handoffs / RUN.md")
        for h in handoffs:
            mtime = datetime.fromtimestamp(h.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            head = "\n".join(redact(line) for line in h.read_text(encoding="utf-8", errors="ignore").splitlines()[:18])
            print(f"### {h} (updated {mtime})\n{head}\n")

    repos = find_git_repos(target)
    if repos:
        print("## Git Activity")
        for repo in repos:
            branch = run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"]) or "?"
            status = run_git(repo, ["status", "--short"])
            log = run_git(repo, ["log", f"--since={args.days} days ago", "-n", "6", "--pretty=format:%ad %h %s", "--date=short"])
            if not status and not log:
                continue
            print(f"### {repo.name} (branch: {branch})")
            if status:
                dirty_lines = status.splitlines()[:10]
                print("Uncommitted:\n" + "\n".join(f"  {l}" for l in dirty_lines))
            if log:
                print("Recent commits:\n" + "\n".join(f"  {l}" for l in log.splitlines()))
            print()

    sessions = scan_claude_sessions(target, cutoff_ts, args.max_items) + scan_agy_sessions(target, cutoff_ts, args.max_items)
    sessions.sort(key=lambda x: x[0], reverse=True)
    if sessions:
        print("## Recent Sessions")
        for ts, src, snippet in sessions[: args.max_items]:
            dt = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            print(f"- [{dt}] {src}: {snippet}")
    else:
        print("## Recent Sessions\n(none matched in window)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
