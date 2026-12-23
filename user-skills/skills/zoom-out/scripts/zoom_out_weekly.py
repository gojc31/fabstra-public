#!/usr/bin/env python3
"""Read-only weekly portfolio health checkup across JC's active client workspaces.

Reuses zoom_out_scan.py (stdlib-only, strictly read-only on client folders) to produce:
- Compact per-client metrics (repos, dirty root repos/files, worktrees, loose root MB,
  overlap clusters, 7-day genuine human prompts)
- Week-over-week deltas against a saved state JSON (never mutates client folders)
- Optional theme-variable HTML card for T3 Code html_preview + html_render
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import zoom_out_scan as zos  # noqa: E402

DEFAULT_CLIENTS: list[str] = []  # pass --clients <name1> <name2> ...


def count_worktrees(client_root: Path) -> int:
    wt_root = client_root / "worktrees"
    if not wt_root.is_dir():
        return 0
    total = 0
    try:
        for grp in wt_root.iterdir():
            if not grp.is_dir():
                continue
            subs = [s for s in grp.iterdir() if s.is_dir()]
            total += len(subs) if subs else 1
    except OSError:
        return total
    return total


def loose_root_mb(client_root: Path) -> float:
    total = 0
    try:
        for p in client_root.iterdir():
            if p.is_file() and p.name.lower() not in zos.STANDARD_ROOT_FILES:
                try:
                    total += p.stat().st_size
                except OSError:
                    pass
    except OSError:
        return 0.0
    return round(total / 1_000_000, 1)


def scan_client_row(
    client_root: Path,
    days: int = 7,
    t3_db: Path | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    now = now or dt.datetime.now(tz=dt.timezone.utc)
    rep = zos.build_report(
        target_path=client_root,
        days=days,
        max_prompts=200,
        use_t3=True,
        use_claude=False,  # T3 SQLite is fast (<0.5s) and covers all providers without scanning GBs weekly
        t3_db=t3_db,
        now=now,
    )
    sp = rep["sprawl"]
    repos = sp["repos"]
    dirty_repos = [r for r in repos if r["dirty_files"] > 0]
    dirty_files = sum(r["dirty_files"] for r in dirty_repos)
    wt_count = count_worktrees(client_root)
    loose_mb = loose_root_mb(client_root)
    stale_dirs = sum(1 for d in sp["non_git_dirs"] if d["stale_30d"])
    clusters = len(sp["overlap_clusters"])
    prompts_7d = len(rep["prompts"])

    flags: list[str] = []
    if wt_count >= 25:
        flags.append(f"{wt_count} worktrees")
    if dirty_files >= 25 or len(dirty_repos) >= 3:
        flags.append(f"{dirty_files} dirty files ({len(dirty_repos)} repos)")
    if loose_mb >= 50.0 or sp["loose_root_files"] >= 20:
        flags.append(f"{sp['loose_root_files']} loose files ({loose_mb:.0f} MB)")
    if stale_dirs >= 15:
        flags.append(f"{stale_dirs} stale folders")
    if clusters >= 5:
        flags.append(f"{clusters} overlap clusters")

    status = "Action" if len(flags) >= 2 or wt_count >= 50 or dirty_files >= 50 else ("Watch" if flags else "Clean")

    return {
        "client": client_root.name,
        "path": str(client_root.resolve()).replace("\\", "/"),
        "status": status,
        "repos": len(repos),
        "dirty_repos": len(dirty_repos),
        "dirty_files": dirty_files,
        "worktrees": wt_count,
        "loose_files": sp["loose_root_files"],
        "loose_mb": loose_mb,
        "stale_dirs": stale_dirs,
        "overlap_clusters": clusters,
        "prompts_7d": prompts_7d,
        "flags": flags,
    }


def apply_deltas(rows: list[dict[str, Any]], prev_state: dict[str, Any] | None) -> None:
    prev_map = {r["client"]: r for r in (prev_state or {}).get("rows", []) if isinstance(r, dict) and "client" in r}
    for row in rows:
        old = prev_map.get(row["client"])
        if not old:
            row["delta"] = None
            continue
        row["delta"] = {
            "worktrees": row["worktrees"] - int(old.get("worktrees", 0)),
            "dirty_files": row["dirty_files"] - int(old.get("dirty_files", 0)),
            "loose_files": row["loose_files"] - int(old.get("loose_files", 0)),
            "stale_dirs": row["stale_dirs"] - int(old.get("stale_dirs", 0)),
        }


def fmt_delta(val: int | None) -> str:
    if val is None or val == 0:
        return ""
    return f" ({'+' if val > 0 else ''}{val})"


def render_markdown(summary: dict[str, Any]) -> str:
    lines = [
        f"# Weekly Client Zoom-Out Checkup — {summary['date']}",
        "",
        f"- **Clients scanned:** {len(summary['rows'])} | "
        f"**Action:** {summary['counts']['Action']} | "
        f"**Watch:** {summary['counts']['Watch']} | "
        f"**Clean:** {summary['counts']['Clean']}",
        f"- **Compared against:** {summary.get('prev_date') or 'baseline (first run)'}",
        "",
        "| Client | Status | Worktrees | Dirty Root Files | Loose Root | 7d Prompts | Top Signals |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in summary["rows"]:
        d = r.get("delta") or {}
        wt = f"{r['worktrees']}{fmt_delta(d.get('worktrees'))}"
        df = f"{r['dirty_files']}{fmt_delta(d.get('dirty_files'))}"
        lf = f"{r['loose_files']} ({r['loose_mb']:.0f} MB)"
        sig = ", ".join(r["flags"]) if r["flags"] else "Healthy"
        lines.append(f"| **{r['client']}** | {r['status']} | {wt} | {df} | {lf} | {r['prompts_7d']} | {sig} |")
    return "\n".join(lines) + "\n"


def render_html(summary: dict[str, Any]) -> str:
    rows_html = []
    for r in summary["rows"]:
        d = r.get("delta") or {}
        badge_cls = "b-bad" if r["status"] == "Action" else ("b-warn" if r["status"] == "Watch" else "b-ok")
        wt_d = fmt_delta(d.get("worktrees"))
        df_d = fmt_delta(d.get("dirty_files"))
        sig = html.escape(", ".join(r["flags"]) if r["flags"] else "Healthy — no clutter spikes")
        rows_html.append(
            "<tr>"
            f"<td><div class='cname'>{html.escape(r['client'])}</div>"
            f"<div class='meta'>{r['repos']} repos · {r['prompts_7d']} prompts/7d</div></td>"
            f"<td><span class='badge {badge_cls}'>{html.escape(r['status'])}</span></td>"
            f"<td class='mono'>{r['worktrees']}{html.escape(wt_d)}</td>"
            f"<td class='mono'>{r['dirty_files']}{html.escape(df_d)}</td>"
            f"<td class='mono'>{r['loose_files']} ({r['loose_mb']:.0f} MB)</td>"
            f"<td class='sig'>{sig}</td>"
            "</tr>"
        )

    c = summary["counts"]
    prev_label = html.escape(summary.get("prev_date") or "Baseline run")
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; font-family: var(--font-sans); color: var(--foreground); font-size: 13px; line-height: 1.45; }}
  .wrap {{ display: flex; flex-direction: column; gap: 12px; }}
  .grid3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: var(--radius); padding: 12px 14px; }}
  .kpi-label {{ font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted-foreground); font-weight: 600; margin-bottom: 4px; }}
  .kpi-val {{ font-size: 20px; font-weight: 700; line-height: 1.15; }}
  .kpi-sub {{ font-size: 11.5px; color: var(--muted-foreground); margin-top: 2px; }}
  .c-bad {{ color: var(--destructive); }}
  .c-warn {{ color: var(--warning); }}
  .c-ok {{ color: var(--success); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th {{ text-align: left; font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted-foreground); padding: 7px 8px; border-bottom: 1px solid var(--border); }}
  td {{ padding: 8px; border-bottom: 1px solid var(--border); vertical-align: top; }}
  tr:last-child td {{ border-bottom: none; }}
  .cname {{ font-weight: 700; white-space: nowrap; }}
  .meta {{ font-size: 11px; color: var(--muted-foreground); font-family: var(--font-mono); margin-top: 2px; white-space: nowrap; }}
  .mono {{ font-family: var(--font-mono); font-size: 11.5px; white-space: nowrap; }}
  .sig {{ font-size: 11.5px; color: var(--muted-foreground); }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 10.5px; font-weight: 600; border: 1px solid var(--border); }}
  .b-bad {{ background: var(--destructive-surface); color: var(--destructive); }}
  .b-warn {{ background: var(--warning-surface); color: var(--warning); }}
  .b-ok {{ background: var(--accent-surface); color: var(--success); }}
</style>
</head>
<body>
<div class="wrap">
  <div class="grid3">
    <div class="card">
      <div class="kpi-label">Action Needed</div>
      <div class="kpi-val c-bad">{c['Action']}</div>
      <div class="kpi-sub">Heavy worktrees / dirty roots</div>
    </div>
    <div class="card">
      <div class="kpi-label">Watch</div>
      <div class="kpi-val c-warn">{c['Watch']}</div>
      <div class="kpi-sub">Minor drift or clutter</div>
    </div>
    <div class="card">
      <div class="kpi-label">Clean</div>
      <div class="kpi-val c-ok">{c['Clean']}</div>
      <div class="kpi-sub">Compared vs: {prev_label}</div>
    </div>
  </div>
  <div class="card" style="padding:12px 14px;">
    <div class="kpi-label" style="margin-bottom:6px;">Weekly Read-Only Client Health ({html.escape(summary['date'])})</div>
    <table>
      <thead>
        <tr>
          <th style="width:21%">Client</th>
          <th style="width:11%">Status</th>
          <th style="width:12%">Worktrees</th>
          <th style="width:13%">Dirty Files</th>
          <th style="width:15%">Loose Root</th>
          <th style="width:28%">Signals</th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
  </div>
</div>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Weekly read-only Zoom-Out checkup across active client workspaces.")
    parser.add_argument("--base-dir", default=r"C:\Users\<you>", help="Parent folder holding client workspaces")
    parser.add_argument("--clients", nargs="*", default=DEFAULT_CLIENTS, help="Client folder names to scan")
    parser.add_argument("--days", type=int, default=7, help="Recent prompt lookback window (default: 7)")
    parser.add_argument(
        "--state",
        default=str(SCRIPT_DIR.parent / "state" / "last-weekly.json"),
        help="Path to state JSON for week-over-week deltas",
    )
    parser.add_argument("--save-state", action="store_true", help="Update the state JSON with this run")
    parser.add_argument("--html-out", help="Write self-contained HTML card to this path")
    parser.add_argument("--md-out", help="Write Markdown summary to this path")
    parser.add_argument("--t3-db", help="Override T3 SQLite DB path")
    args = parser.parse_args(argv)

    base = Path(args.base_dir)
    now = dt.datetime.now(tz=dt.timezone.utc)
    t3_db = Path(args.t3_db) if args.t3_db else None

    rows: list[dict[str, Any]] = []
    for name in args.clients:
        cpath = base / name
        if cpath.is_dir():
            rows.append(scan_client_row(cpath, days=max(1, args.days), t3_db=t3_db, now=now))

    # Sort: Action -> Watch -> Clean, then by worktrees + dirty_files descending
    order = {"Action": 0, "Watch": 1, "Clean": 2}
    rows.sort(key=lambda r: (order.get(r["status"], 9), -(r["worktrees"] + r["dirty_files"])))

    state_path = Path(args.state)
    prev_state: dict[str, Any] | None = None
    if state_path.is_file():
        try:
            prev_state = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            prev_state = None

    apply_deltas(rows, prev_state)

    counts = {
        "Action": sum(1 for r in rows if r["status"] == "Action"),
        "Watch": sum(1 for r in rows if r["status"] == "Watch"),
        "Clean": sum(1 for r in rows if r["status"] == "Clean"),
    }
    summary = {
        "date": now.strftime("%Y-%m-%d"),
        "scanned_at": now.strftime("%Y-%m-%d %H:%M UTC"),
        "prev_date": (prev_state or {}).get("date"),
        "counts": counts,
        "rows": rows,
    }

    if args.save_state:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md = render_markdown(summary)
    if args.md_out:
        out_p = Path(args.md_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(md, encoding="utf-8")

    if args.html_out:
        h_p = Path(args.html_out)
        h_p.parent.mkdir(parents=True, exist_ok=True)
        h_p.write_text(render_html(summary), encoding="utf-8")

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
