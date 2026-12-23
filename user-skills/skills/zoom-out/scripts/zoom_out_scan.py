#!/usr/bin/env python3
"""Read-only Zoom-Out scanner: mines genuine recent user prompts (T3 Code + Claude Code),
inventories cross-repo/workspace sprawl & overlap clusters, and extracts client Keep-List rules.

Stdlib-only, strictly read-only on target directories, and secret-redacting.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

BOILERPLATE_PREFIXES = (
    "[T3 Code:",
    "Delegated task node:",
    "This session is being continued from a previous conversation",
    "Context handoff (",
    "Continue where you left off.",
    "Note: the T3 server restarted",
    "<task-notification>",
    "<local-command-caveat>",
    "<command-name>",
    "<command-message>",
    "<system-reminder>",
    "Base directory for this skill:",
    "[Request interrupted by user",
    "T3 Code stopped watching pull request",
)

SECRET_PATTERNS = [
    (re.compile(r"\b(sk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_\-]{16,})\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\b(gh[pousr]_[A-Za-z0-9_]{20,})\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\b(AIza[0-9A-Za-z_\-]{25,})\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"\b(xox[baprs]-[0-9A-Za-z\-]{15,})\b"), "[REDACTED_SLACK_TOKEN]"),
    (re.compile(r"\b(Bearer\s+[A-Za-z0-9_\-\.=]{20,})\b", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"\b(eyJ[A-Za-z0-9_\-]{15,}\.[A-Za-z0-9_\-]{15,}\.[A-Za-z0-9_\-]{10,})\b"), "[REDACTED_JWT]"),
    (
        re.compile(r"(?i)((?:api[_-]?key|secret|token|password|passwd|pat)\s*[:=]\s*['\"]?)([A-Za-z0-9_\-\./+=]{16,})(['\"]?)"),
        r"\1[REDACTED_SECRET]\3",
    ),
]

KEEP_LIST_KEYWORDS = re.compile(
    r"(?i)\b(never|hard rule|do not|don't|frozen|non-negotiable|guardrail|landmine|scope safety|token|refresh token|lock|noindex|must stay|read-only)\b"
)

SKIP_WALK_DIRS = {
    "node_modules",
    ".git",
    ".venv",
    ".venvs",
    "venv",
    "__pycache__",
    ".next",
    "dist",
    "build",
    ".pytest_cache",
    ".ruff_cache",
    ".cache",
}

STANDARD_ROOT_FILES = {
    "agents.md",
    "claude.md",
    "readme.md",
    "projects.md",
    "status.md",
    "design.md",
    "skill.md",
    ".gitignore",
    ".gitattributes",
    ".env",
    ".env.example",
    ".mcp.json",
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "pyproject.toml",
    "tsconfig.json",
}

DATED_FOLDER_RE = re.compile(r"20\d{2}[-_]?\d{2}(?:[-_]?\d{2})?|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\d{2}", re.I)


def redact_secrets(text: str) -> str:
    out = text
    for pat, repl in SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


def unwrap_user_text(raw: str) -> str:
    text = raw.strip()
    if "<user_request>" in text and "</user_request>" in text:
        text = text.split("<user_request>", 1)[1].split("</user_request>", 1)[0].strip()
    return text


def is_genuine_user_prompt(text: str) -> bool:
    if not text:
        return False
    stripped = text.strip()
    if not stripped:
        return False
    for pref in BOILERPLATE_PREFIXES:
        if stripped.startswith(pref):
            return False
    return True


def parse_iso_dt(value: Any) -> dt.datetime | None:
    if not value:
        return None
    if isinstance(value, (int, float)):
        # Epoch ms or seconds
        ts = float(value)
        if ts > 1e12:
            ts /= 1000.0
        try:
            return dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc)
        except (OSError, OverflowError, ValueError):
            return None
    s = str(value).strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed
    except ValueError:
        return None


def extract_t3_prompts(
    target_path: Path,
    db_path: Path,
    since_dt: dt.datetime,
    max_rows: int = 1500,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    meta: dict[str, Any] = {"source": "t3_sqlite", "available": False, "matched_projects": [], "total_scanned": 0}
    if not db_path.exists():
        return [], meta

    norm_target = os.path.normcase(os.path.normpath(str(target_path.resolve())))
    prompts: list[dict[str, Any]] = []
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=3.0)
    except sqlite3.Error as exc:
        meta["error"] = str(exc)
        return [], meta

    try:
        meta["available"] = True
        cur = con.cursor()
        proj_rows = cur.execute(
            "SELECT project_id, title, workspace_root FROM projection_projects WHERE deleted_at IS NULL"
        ).fetchall()
        matched_ids: list[str] = []
        parent_ids: list[tuple[int, str, str, str]] = []
        for pid, title, wroot in proj_rows:
            if not wroot:
                continue
            norm_w = os.path.normcase(os.path.normpath(wroot))
            if norm_target == norm_w or norm_w.startswith(norm_target + os.sep):
                matched_ids.append(pid)
                meta["matched_projects"].append({"project_id": pid, "title": title, "workspace_root": wroot})
            elif norm_target.startswith(norm_w + os.sep):
                # Keep deepest parent only as fallback when target is a subfolder without its own T3 project
                parent_ids.append((len(norm_w), pid, title, wroot))

        if not matched_ids and parent_ids:
            # Never fall back to home directory root (e.g. C:\Users\<you>) when scanning a client subfolder
            parent_ids.sort(reverse=True)
            _, pid, title, wroot = parent_ids[0]
            if os.path.normcase(os.path.normpath(wroot)) != os.path.normcase(os.path.normpath(str(Path.home()))):
                matched_ids.append(pid)
                meta["matched_projects"].append({"project_id": pid, "title": title, "workspace_root": wroot})

        if not matched_ids:
            return [], meta

        placeholders = ",".join("?" for _ in matched_ids)
        sql = f"""
            SELECT m.created_at, t.thread_id, t.title, m.payload_json
            FROM orchestration_v2_projection_messages m
            JOIN orchestration_v2_projection_threads t ON m.thread_id = t.thread_id
            WHERE m.role = 'user'
              AND t.deleted_at IS NULL
              AND t.project_id IN ({placeholders})
              AND t.thread_id NOT IN (
                  SELECT child_thread_id
                  FROM orchestration_v2_projection_subagents
                  WHERE child_thread_id IS NOT NULL
              )
              AND t.thread_id NOT LIKE 'thread:delegated-task:%'
              AND t.thread_id NOT LIKE 'scheduled-task:%'
            ORDER BY m.created_at DESC
            LIMIT ?
        """
        rows = cur.execute(sql, (*matched_ids, max_rows)).fetchall()
        meta["total_scanned"] = len(rows)
        for created_at, thread_id, thread_title, payload_json in rows:
            ts = parse_iso_dt(created_at)
            if ts and ts < since_dt:
                continue
            try:
                payload = json.loads(payload_json) if payload_json else {}
            except json.JSONDecodeError:
                continue
            if not isinstance(payload, dict):
                continue
            if payload.get("delegatedCompletion") or payload.get("notification"):
                continue
            created_by = str(payload.get("createdBy") or "").lower()
            if created_by and created_by != "user":
                continue
            creation_src = str(payload.get("creationSource") or "").lower()
            if creation_src in {"server", "system", "subagent", "delegated", "scheduled", "notification"}:
                continue
            raw_text = str(payload.get("text") or payload.get("content") or "")
            text = unwrap_user_text(raw_text)
            if not is_genuine_user_prompt(text):
                continue
            prompts.append(
                {
                    "timestamp": ts.isoformat() if ts else str(created_at or ""),
                    "dt": ts,
                    "source": "t3",
                    "thread": str(thread_title or thread_id or ""),
                    "text": redact_secrets(text),
                }
            )
    finally:
        con.close()

    return prompts, meta


def extract_claude_jsonl_prompts(
    target_path: Path,
    claude_projects_dir: Path,
    since_dt: dt.datetime,
    max_files: int = 80,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    meta: dict[str, Any] = {
        "source": "claude_jsonl",
        "available": claude_projects_dir.exists(),
        "matched_dirs": 0,
        "total_jsonl_files": 0,
        "total_jsonl_mb": 0.0,
        "files_scanned": 0,
    }
    if not claude_projects_dir.exists():
        return [], meta

    slug = target_path.name.replace(" ", "-").lower()
    matched_dirs: list[Path] = []
    for entry in claude_projects_dir.iterdir():
        if entry.is_dir() and slug in entry.name.lower():
            matched_dirs.append(entry)
    meta["matched_dirs"] = len(matched_dirs)

    all_files: list[tuple[float, int, Path]] = []
    for d in matched_dirs:
        for fp in d.glob("*.jsonl"):
            try:
                st = fp.stat()
            except OSError:
                continue
            all_files.append((st.st_mtime, st.st_size, fp))

    meta["total_jsonl_files"] = len(all_files)
    meta["total_jsonl_mb"] = round(sum(sz for _, sz, _ in all_files) / (1024 * 1024), 1)
    all_files.sort(key=lambda x: x[0], reverse=True)

    since_epoch = since_dt.timestamp()
    recent_files = [fp for mtime, _, fp in all_files if mtime >= since_epoch][:max_files]
    meta["files_scanned"] = len(recent_files)

    prompts: list[dict[str, Any]] = []
    for fp in recent_files:
        proj_name = fp.parent.name
        try:
            with fp.open("r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"type":"user"' not in line and '"type": "user"' not in line:
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if obj.get("type") != "user" or obj.get("isMeta") or obj.get("isSidechain"):
                        continue
                    ts = parse_iso_dt(obj.get("timestamp"))
                    if ts and ts < since_dt:
                        continue
                    msg = obj.get("message") or {}
                    ct = msg.get("content")
                    if isinstance(ct, str):
                        raw_text = ct
                    elif isinstance(ct, list):
                        parts = [
                            str(item.get("text") or "")
                            for item in ct
                            if isinstance(item, dict) and item.get("type") == "text"
                        ]
                        raw_text = "\n".join(p.strip() for p in parts if p.strip())
                    else:
                        continue
                    text = unwrap_user_text(raw_text)
                    if not is_genuine_user_prompt(text):
                        continue
                    prompts.append(
                        {
                            "timestamp": ts.isoformat() if ts else "",
                            "dt": ts,
                            "source": "claude",
                            "thread": proj_name,
                            "text": redact_secrets(text),
                        }
                    )
        except OSError:
            continue

    return prompts, meta


def merge_and_dedupe_prompts(
    prompts: list[dict[str, Any]],
    max_prompts: int,
    max_chars_per_prompt: int = 360,
) -> list[dict[str, Any]]:
    prompts_sorted = sorted(
        prompts,
        key=lambda p: p["dt"] or dt.datetime.min.replace(tzinfo=dt.timezone.utc),
        reverse=True,
    )
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for p in prompts_sorted:
        norm = re.sub(r"\s+", " ", p["text"].strip()).lower()
        if not norm:
            continue
        key = norm[:160]
        if key in seen:
            continue
        seen.add(key)
        clipped = re.sub(r"\s+", " ", p["text"].strip())
        if len(clipped) > max_chars_per_prompt:
            clipped = clipped[: max_chars_per_prompt - 3].rstrip() + "..."
        out.append(
            {
                "timestamp": p["timestamp"][:16] if p["timestamp"] else "unknown",
                "dt": p["dt"],
                "source": p["source"],
                "thread": p["thread"],
                "text": clipped,
            }
        )
        if len(out) >= max_prompts:
            break
    return out


def run_git(repo: Path, args: list[str], timeout: int = 6) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def scan_workspace_sprawl(target_path: Path, now: dt.datetime) -> dict[str, Any]:
    repos: list[dict[str, Any]] = []
    non_git_dirs: list[dict[str, Any]] = []
    loose_files_by_ext: collections.Counter[str] = collections.Counter()
    loose_file_count = 0
    worktree_dirs: list[str] = []
    rule_files: list[dict[str, Any]] = []

    def inspect_repo(repo_dir: Path) -> dict[str, Any]:
        rel = str(repo_dir.relative_to(target_path)) if repo_dir != target_path else "(root)"
        ls_out = run_git(repo_dir, ["ls-files"])
        tracked = len(ls_out.splitlines()) if ls_out else 0
        last_line = run_git(repo_dir, ["log", "-1", "--format=%cs\t%s"])
        last_date, last_subj = ("", "")
        if "\t" in last_line:
            last_date, last_subj = last_line.split("\t", 1)
        elif last_line:
            last_date = last_line
        status_out = run_git(repo_dir, ["status", "--porcelain"])
        dirty = len(status_out.splitlines()) if status_out else 0
        branch = run_git(repo_dir, ["rev-parse", "--abbrev-ref", "HEAD"])
        return {
            "path": rel.replace("\\", "/"),
            "tracked_files": tracked,
            "last_commit_date": last_date or "no-commits",
            "last_commit_subject": last_subj[:90],
            "dirty_files": dirty,
            "branch": branch or "unknown",
        }

    # Root repo check
    if (target_path / ".git").exists():
        repos.append(inspect_repo(target_path))

    for name in ("AGENTS.md", "CLAUDE.md"):
        rf = target_path / name
        if rf.is_file():
            try:
                lines = rf.read_text(encoding="utf-8", errors="replace").splitlines()
                rule_files.append({"path": name, "lines": len(lines)})
            except OSError:
                pass

    stale_cutoff = now - dt.timedelta(days=30)
    try:
        entries = sorted(target_path.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        entries = []

    for entry in entries:
        name = entry.name
        if entry.is_file():
            if name.lower() not in STANDARD_ROOT_FILES:
                loose_file_count += 1
                ext = entry.suffix.lower() or "(no-ext)"
                loose_files_by_ext[ext] += 1
            continue
        if not entry.is_dir():
            continue
        if name in SKIP_WALK_DIRS:
            continue
        if name == "worktrees":
            for sub in entry.iterdir():
                if sub.is_dir():
                    worktree_dirs.append(sub.name)
            continue

        # Check depth-1 git repo
        if (entry / ".git").exists():
            repos.append(inspect_repo(entry))
            for rname in ("AGENTS.md", "CLAUDE.md"):
                rf = entry / rname
                if rf.is_file():
                    try:
                        rule_files.append(
                            {"path": f"{name}/{rname}", "lines": len(rf.read_text(encoding="utf-8", errors="replace").splitlines())}
                        )
                    except OSError:
                        pass
            continue

        # Check depth-2 git repos (skip hidden dirs like .fabstra unless wanted)
        found_nested = False
        if not name.startswith("."):
            try:
                for sub in sorted(entry.iterdir(), key=lambda p: p.name.lower()):
                    if sub.is_dir() and sub.name not in SKIP_WALK_DIRS and (sub / ".git").exists():
                        repos.append(inspect_repo(sub))
                        found_nested = True
            except OSError:
                pass

        if not found_nested and not name.startswith("."):
            try:
                mtime = dt.datetime.fromtimestamp(entry.stat().st_mtime, tz=dt.timezone.utc)
            except OSError:
                mtime = now
            non_git_dirs.append(
                {
                    "name": name,
                    "last_modified": mtime.strftime("%Y-%m-%d"),
                    "stale_30d": mtime < stale_cutoff,
                    "dated_snapshot": bool(DATED_FOLDER_RE.search(name)),
                }
            )

    # Detect overlap/duplicate clusters across repo + non-git folder names
    all_names: list[str] = [r["path"] for r in repos if r["path"] != "(root)"] + [d["name"] for d in non_git_dirs]
    clusters: dict[str, list[str]] = collections.defaultdict(list)
    for item in all_names:
        base = item.split("/")[-1].lower()
        tokens = [t for t in re.split(r"[-_\s]+", base) if t and not t.isdigit() and t not in {"the", "app", "v1", "v2"}]
        if not tokens:
            continue
        # Cluster by first token (e.g. billing, portal, sync, crm, docs)
        clusters[tokens[0]].append(item)
        # Also cluster by notable suffix (mcp, dashboard, studio, demo)
        if len(tokens) >= 2 and tokens[-1] in {"mcp", "dashboard", "studio", "demo", "backup", "sync", "watch"}:
            clusters[f"*-{tokens[-1]}"].append(item)

    overlap_clusters = {
        k: sorted(set(v))
        for k, v in sorted(clusters.items())
        if len(set(v)) >= 2
    }

    repos.sort(key=lambda r: (r["last_commit_date"], r["tracked_files"]), reverse=True)
    non_git_dirs.sort(key=lambda d: d["last_modified"], reverse=True)

    return {
        "repos": repos,
        "non_git_dirs": non_git_dirs,
        "overlap_clusters": overlap_clusters,
        "loose_root_files": loose_file_count,
        "loose_files_by_ext": dict(loose_files_by_ext.most_common(10)),
        "worktree_groups": sorted(worktree_dirs),
        "rule_files": rule_files,
    }


def extract_keep_list(target_path: Path) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    seen: set[str] = set()
    for fname in ("AGENTS.md", "CLAUDE.md"):
        fpath = target_path / fname
        if not fpath.is_file():
            continue
        try:
            lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines, start=1):
            clean = line.strip().lstrip("-* ").strip()
            if not clean or clean.startswith("#") or len(clean) < 12:
                continue
            if KEEP_LIST_KEYWORDS.search(clean):
                norm = clean.lower()[:100]
                if norm in seen:
                    continue
                seen.add(norm)
                items.append({"source": f"{fname}:{idx}", "rule": redact_secrets(clean[:220])})
    return items


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append(f"# Zoom-Out Scan: {report['target_name']}")
    lines.append("")
    lines.append(f"- **Target:** `{report['target_path']}`")
    lines.append(f"- **Scanned at:** {report['scanned_at']}")
    lines.append(f"- **Prompt window:** last {report['days']} days (recency-weighted, human prompts only)")
    lines.append("")

    # Keep-List first so safety rules are impossible to miss
    lines.append("## 1. Client Keep-List (Do Not Propose Removing)")
    kl = report["keep_list"]
    if kl:
        for item in kl:
            lines.append(f"- `{item['source']}` — {item['rule']}")
    else:
        lines.append("- No explicit guardrails found in root `AGENTS.md` / `CLAUDE.md` (still verify before recommending deletions).")
    lines.append("")

    # Sprawl summary
    sp = report["sprawl"]
    lines.append("## 2. Workspace & Cross-Repo Sprawl")
    lines.append(
        f"- **Git repos found:** {len(sp['repos'])} | "
        f"**Non-git folders:** {len(sp['non_git_dirs'])} "
        f"({sum(1 for d in sp['non_git_dirs'] if d['dated_snapshot'])} dated snapshots, "
        f"{sum(1 for d in sp['non_git_dirs'] if d['stale_30d'])} stale >30d) | "
        f"**Loose root files:** {sp['loose_root_files']}"
    )
    if sp["loose_files_by_ext"]:
        ext_str = ", ".join(f"{k}: {v}" for k, v in sp["loose_files_by_ext"].items())
        lines.append(f"- **Loose file types:** {ext_str}")
    if sp["worktree_groups"]:
        lines.append(f"- **Worktree groups:** {', '.join(sp['worktree_groups'])}")
    lines.append("")

    if sp["repos"]:
        lines.append("### Git Repositories")
        lines.append("| Repo | Tracked Files | Dirty | Last Commit | Latest Subject |")
        lines.append("| --- | ---: | ---: | --- | --- |")
        for r in sp["repos"]:
            subj = r["last_commit_subject"].replace("|", "\\|")
            lines.append(
                f"| `{r['path']}` | {r['tracked_files']} | {r['dirty_files']} | {r['last_commit_date']} | {subj} |"
            )
        lines.append("")

    if sp["overlap_clusters"]:
        lines.append("### Overlap / Duplication Clusters (Candidates to Consolidate or Retire)")
        for cluster, members in sp["overlap_clusters"].items():
            lines.append(f"- **`{cluster}`** ({len(members)}): {', '.join(f'`{m}`' for m in members)}")
        lines.append("")

    if sp["non_git_dirs"]:
        lines.append("### Non-Git Folders (Most Recent First, Top 25)")
        for d in sp["non_git_dirs"][:25]:
            flags = []
            if d["dated_snapshot"]:
                flags.append("dated")
            if d["stale_30d"]:
                flags.append("stale>30d")
            flag_str = f" [{', '.join(flags)}]" if flags else ""
            lines.append(f"- `{d['name']}` ({d['last_modified']}){flag_str}")
        if len(sp["non_git_dirs"]) > 25:
            lines.append(f"- ... and {len(sp['non_git_dirs']) - 25} more non-git folders")
        lines.append("")

    # Prompt history digest
    pm = report["prompt_meta"]
    lines.append("## 3. Genuine User-Prompt Intent Digest")
    lines.append(
        f"- **Prompts extracted:** {len(report['prompts'])} "
        f"(T3 SQLite scanned: {pm['t3'].get('total_scanned', 0)}; "
        f"Claude JSONL archive: {pm['claude'].get('total_jsonl_files', 0)} files / "
        f"{pm['claude'].get('total_jsonl_mb', 0.0)} MB, scanned {pm['claude'].get('files_scanned', 0)} recent)"
    )

    if report["top_threads"]:
        lines.append("- **Most active recent threads:**")
        for title, count in report["top_threads"][:12]:
            lines.append(f"  - `{title}` ({count} user prompts)")
    lines.append("")

    for bucket_label, items in report["prompt_buckets"].items():
        if not items:
            continue
        lines.append(f"### {bucket_label} ({len(items)} prompts)")
        for p in items:
            thr = p["thread"][:40]
            lines.append(f"- `[{p['timestamp']}]` ({p['source']} · {thr}) {p['text']}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_report(
    target_path: Path,
    days: int = 60,
    max_prompts: int = 120,
    use_t3: bool = True,
    use_claude: bool = True,
    t3_db: Path | None = None,
    claude_projects_dir: Path | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    now = now or dt.datetime.now(tz=dt.timezone.utc)
    since_dt = now - dt.timedelta(days=days)

    home = Path.home()
    t3_db = t3_db or (home / ".t3" / "userdata" / "statev2.sqlite")
    claude_projects_dir = claude_projects_dir or (home / ".claude" / "projects")

    raw_prompts: list[dict[str, Any]] = []
    t3_meta: dict[str, Any] = {"available": False}
    claude_meta: dict[str, Any] = {"available": False}

    if use_t3:
        p_t3, t3_meta = extract_t3_prompts(target_path, t3_db, since_dt)
        raw_prompts.extend(p_t3)
    if use_claude:
        p_cl, claude_meta = extract_claude_jsonl_prompts(target_path, claude_projects_dir, since_dt)
        raw_prompts.extend(p_cl)

    merged = merge_and_dedupe_prompts(raw_prompts, max_prompts=max_prompts)

    # Recency buckets
    b_7d: list[dict[str, Any]] = []
    b_30d: list[dict[str, Any]] = []
    b_older: list[dict[str, Any]] = []
    thread_counts: collections.Counter[str] = collections.Counter()
    cut_7 = now - dt.timedelta(days=7)
    cut_30 = now - dt.timedelta(days=30)

    serializable_prompts: list[dict[str, Any]] = []
    for p in merged:
        thread_counts[p["thread"]] += 1
        item = {k: v for k, v in p.items() if k != "dt"}
        serializable_prompts.append(item)
        pdt = p["dt"]
        if pdt and pdt >= cut_7:
            b_7d.append(item)
        elif pdt and pdt >= cut_30:
            b_30d.append(item)
        else:
            b_older.append(item)

    return {
        "target_name": target_path.name,
        "target_path": str(target_path.resolve()).replace("\\", "/"),
        "scanned_at": now.strftime("%Y-%m-%d %H:%M UTC"),
        "days": days,
        "keep_list": extract_keep_list(target_path),
        "sprawl": scan_workspace_sprawl(target_path, now),
        "prompt_meta": {"t3": t3_meta, "claude": claude_meta},
        "top_threads": thread_counts.most_common(15),
        "prompts": serializable_prompts,
        "prompt_buckets": {
            "Last 7 Days (Highest Intent Weight)": b_7d,
            "8-30 Days Ago": b_30d,
            "31+ Days Ago": b_older,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only Zoom-Out scanner: recent user prompts + cross-repo sprawl + Keep-List."
    )
    parser.add_argument("target", help="Client folder or project directory to scan (read-only)")
    parser.add_argument("--days", type=int, default=60, help="Lookback window for prompts (default: 60)")
    parser.add_argument("--max-prompts", type=int, default=120, help="Max deduplicated prompts to keep (default: 120)")
    parser.add_argument("--format", choices=("md", "json"), default="md", help="Output format (default: md)")
    parser.add_argument("--out", help="Optional output file path")
    parser.add_argument("--no-t3", action="store_true", help="Skip T3 Code SQLite prompt extraction")
    parser.add_argument("--no-claude", action="store_true", help="Skip Claude Code JSONL prompt extraction")
    parser.add_argument("--t3-db", help="Override T3 SQLite database path")
    parser.add_argument("--claude-projects", help="Override Claude projects directory path")
    args = parser.parse_args(argv)

    target_path = Path(args.target).resolve()
    if not target_path.is_dir():
        print(f"Error: target directory not found: {target_path}", file=sys.stderr)
        return 2

    report = build_report(
        target_path=target_path,
        days=max(1, args.days),
        max_prompts=max(1, args.max_prompts),
        use_t3=not args.no_t3,
        use_claude=not args.no_claude,
        t3_db=Path(args.t3_db) if args.t3_db else None,
        claude_projects_dir=Path(args.claude_projects) if args.claude_projects else None,
    )

    output = json.dumps(report, indent=2, ensure_ascii=False) if args.format == "json" else render_markdown(report)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"Wrote zoom-out scan to {out_path}")
    else:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
