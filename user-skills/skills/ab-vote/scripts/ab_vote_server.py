#!/usr/bin/env python3
"""Tiny zero-dependency local blind A/B voting server for personal RLHF.

Usage:
    python -I ab_vote_server.py --manifest manifest.json --out votes.json [--port 0] [--seed 42] [--no-shuffle]
"""

from __future__ import annotations

import argparse
import hashlib
import html as html_mod
import json
import mimetypes
import os
import random
import signal
import sys
import threading
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

DEFAULT_TAGS = [
    "Better layout",
    "Less clutter / slop",
    "Crisper text & data",
    "Stronger direction",
    "Wrong number / typo",
    "Label overlap / clip",
    "Low contrast",
]


def load_manifest(manifest_path: Path, seed: int, shuffle: bool) -> dict[str, Any]:
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    base_dir = manifest_path.parent.resolve()
    default_tags = raw.get("default_tags") or DEFAULT_TAGS
    pairs_out: list[dict[str, Any]] = []
    asset_map: dict[str, Path] = {}

    for idx, pair in enumerate(raw.get("pairs", [])):
        pair_id = str(pair.get("id") or f"pair-{idx + 1:02d}")
        kind = str(pair.get("kind") or "text").lower()
        side_a = dict(pair["a"])
        side_b = dict(pair["b"])

        # Deterministic per-pair blind swap when shuffle is enabled
        swapped = False
        if shuffle:
            h = int(hashlib.sha256(f"{seed}:{pair_id}".encode("utf-8")).hexdigest()[:8], 16)
            swapped = (h % 2) == 1

        left_raw, right_raw = (side_b, side_a) if swapped else (side_a, side_b)

        def normalize_side(side: dict[str, Any], slot: str) -> dict[str, Any]:
            item: dict[str, Any] = {
                "variant": str(side.get("variant") or f"{pair_id}-{slot}"),
                "kind": str(side.get("kind") or kind).lower(),
            }
            src = side.get("src")
            if src:
                p = Path(src)
                if not p.is_absolute():
                    p = (base_dir / p).resolve()
                asset_key = f"{pair_id}_{slot}{p.suffix}"
                asset_map[asset_key] = p
                item["asset_url"] = f"/assets/{asset_key}"
                if item["kind"] in ("text", "code") and "content" not in side:
                    try:
                        item["content"] = p.read_text(encoding="utf-8")
                    except OSError as exc:
                        item["content"] = f"[Failed to read {p}: {exc}]"
                elif item["kind"] == "html" and "content" not in side:
                    item["iframe_url"] = item["asset_url"]
            if "content" in side:
                item["content"] = str(side["content"])
            return item

        left_item = normalize_side(left_raw, "A")
        right_item = normalize_side(right_raw, "B")

        pairs_out.append(
            {
                "id": pair_id,
                "index": idx,
                "title": str(pair.get("title") or pair_id),
                "subtitle": str(pair.get("subtitle") or ""),
                "kind": kind,
                "tags": pair.get("tags") or default_tags,
                "swapped": swapped,
                "A": left_item,
                "B": right_item,
            }
        )

    return {
        "title": str(raw.get("title") or "Blind A/B Comparison"),
        "manifest_path": str(manifest_path.resolve()),
        "pairs": pairs_out,
        "asset_map": asset_map,
    }


def load_existing_votes(out_path: Path) -> dict[str, Any]:
    if out_path.exists():
        try:
            data = json.loads(out_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("votes"), dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {"updated_at": None, "votes": {}, "summary": {}}


def compute_summary(pairs: list[dict[str, Any]], votes: dict[str, Any]) -> dict[str, Any]:
    by_variant: dict[str, dict[str, int]] = {}
    tag_counts: dict[str, int] = {}
    outcomes = {"A": 0, "B": 0, "tie": 0, "both_weak": 0, "skip": 0}

    def ensure_variant(name: str) -> dict[str, int]:
        return by_variant.setdefault(name, {"wins": 0, "losses": 0, "ties": 0, "both_weak": 0, "skips": 0})

    for p in pairs:
        v = votes.get(p["id"])
        if not v:
            continue
        choice = v.get("choice")
        if choice in outcomes:
            outcomes[choice] += 1
        va = p["A"]["variant"]
        vb = p["B"]["variant"]
        ensure_variant(va)
        ensure_variant(vb)
        if choice == "A":
            by_variant[va]["wins"] += 1
            by_variant[vb]["losses"] += 1
        elif choice == "B":
            by_variant[vb]["wins"] += 1
            by_variant[va]["losses"] += 1
        elif choice == "tie":
            by_variant[va]["ties"] += 1
            by_variant[vb]["ties"] += 1
        elif choice == "both_weak":
            by_variant[va]["both_weak"] += 1
            by_variant[vb]["both_weak"] += 1
        elif choice == "skip":
            by_variant[va]["skips"] += 1
            by_variant[vb]["skips"] += 1
        for t in v.get("tags") or []:
            tag_counts[t] = tag_counts.get(t, 0) + 1

    return {
        "total_pairs": len(pairs),
        "voted_pairs": len(votes),
        "outcomes": outcomes,
        "by_variant": by_variant,
        "tag_counts": dict(sorted(tag_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
    }


INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Blind A/B Vote</title>
<style>
  :root {
    --bg: #0f1115;
    --panel: #161922;
    --card: #1b1f2b;
    --border: #2a3040;
    --text: #e9edf5;
    --muted: #939db3;
    --accent: #6aa3ff;
    --accent-bg: rgba(106, 163, 255, 0.16);
    --btn-primary: #e9edf5;
    --btn-primary-text: #0f1115;
    --good: #34d399;
  }
  @media (prefers-color-scheme: light) {
    :root {
      --bg: #f6f7f9;
      --panel: #ffffff;
      --card: #ffffff;
      --border: #dfe3eb;
      --text: #151923;
      --muted: #5d667a;
      --accent: #2563eb;
      --accent-bg: rgba(37, 99, 235, 0.10);
      --btn-primary: #151923;
      --btn-primary-text: #ffffff;
      --good: #059669;
    }
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.45;
  }
  header {
    display: flex; align-items: center; justify-content: space-between; gap: 16px;
    padding: 14px 22px; border-bottom: 1px solid var(--border); background: var(--panel);
    position: sticky; top: 0; z-index: 10;
  }
  .title-block h1 { margin: 0; font-size: 16px; font-weight: 600; }
  .title-block .sub { font-size: 12px; color: var(--muted); }
  .nav-block { display: flex; align-items: center; gap: 8px; }
  .pill {
    font-size: 12px; padding: 4px 10px; border-radius: 999px;
    border: 1px solid var(--border); color: var(--muted); background: var(--card);
  }
  .pill.done { color: var(--good); border-color: var(--good); }
  button {
    font: inherit; cursor: pointer; border-radius: 8px; border: 1px solid var(--border);
    background: var(--card); color: var(--text); padding: 7px 12px; font-size: 13px;
    transition: transform 0.05s ease, border-color 0.15s ease, background 0.15s ease;
  }
  button:hover { border-color: var(--accent); }
  button:active { transform: translateY(1px); }
  button.primary {
    background: var(--btn-primary); color: var(--btn-primary-text); border-color: transparent; font-weight: 600;
  }
  button.selected {
    background: var(--accent); color: #fff; border-color: var(--accent); font-weight: 600;
  }
  main { max-width: 1520px; margin: 0 auto; padding: 18px 22px 28px; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
  @media (max-width: 900px) { .grid { grid-template-columns: 1fr; } }
  .option-card {
    background: var(--card); border: 2px solid var(--border); border-radius: 12px;
    overflow: hidden; display: flex; flex-direction: column;
  }
  .option-card.picked { border-color: var(--accent); }
  .option-body {
    flex: 1; min-height: 360px; max-height: 62vh; overflow: auto;
    display: flex; align-items: center; justify-content: center; background: var(--panel);
  }
  .option-body img {
    max-width: 100%; max-height: 60vh; object-fit: contain; cursor: zoom-in; display: block;
  }
  .option-body iframe {
    width: 100%; height: 58vh; border: 0; background: #fff;
  }
  .option-body pre, .option-body .text-box {
    width: 100%; height: 100%; margin: 0; padding: 16px; white-space: pre-wrap;
    word-break: break-word; font-size: 13px; align-self: flex-start;
  }
  .option-body pre { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
  .option-label {
    padding: 10px 14px; font-size: 13px; font-weight: 600; border-top: 1px solid var(--border);
    display: flex; justify-content: space-between; align-items: center;
  }
  .controls {
    margin-top: 18px; display: flex; flex-direction: column; align-items: center; gap: 12px;
  }
  .tags { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; max-width: 960px; }
  .tag {
    font-size: 12px; padding: 5px 11px; border-radius: 999px;
    border: 1px solid var(--border); background: var(--card); color: var(--muted);
  }
  .tag.active { background: var(--accent-bg); color: var(--accent); border-color: var(--accent); font-weight: 600; }
  .note-input {
    width: min(640px, 100%); padding: 9px 13px; border-radius: 9px;
    border: 1px solid var(--border); background: var(--panel); color: var(--text); font: inherit; font-size: 13px;
  }
  .vote-row { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; }
  .kbd {
    font-size: 11px; opacity: 0.7; margin-left: 6px; padding: 1px 5px;
    border-radius: 4px; border: 1px solid currentColor;
  }
  .footer-hint { font-size: 12px; color: var(--muted); text-align: center; }
  .lightbox {
    position: fixed; inset: 0; background: rgba(0,0,0,0.86); display: none;
    align-items: center; justify-content: center; z-index: 100; padding: 24px; cursor: zoom-out;
  }
  .lightbox.open { display: flex; }
  .lightbox img { max-width: 96vw; max-height: 94vh; object-fit: contain; border-radius: 8px; }
  .summary-panel {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    padding: 20px; max-width: 860px; margin: 16px auto;
  }
  table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); font-weight: 600; }
</style>
</head>
<body>
<header>
  <div class="title-block">
    <h1 id="pairTitle">Loading…</h1>
    <div class="sub" id="pairSubtitle"></div>
  </div>
  <div class="nav-block">
    <span class="pill" id="progressPill">0 / 0</span>
    <button id="prevBtn" title="Previous (Left arrow)">← Prev</button>
    <button id="nextBtn" title="Next (Right arrow)">Next →</button>
    <button id="summaryBtn">Reveal Summary</button>
  </div>
</header>

<main id="appMain">
  <div id="voteView">
    <div class="grid">
      <div class="option-card" id="cardA">
        <div class="option-body" id="bodyA"></div>
        <div class="option-label"><span>Option A</span><span class="sub" id="revealA"></span></div>
      </div>
      <div class="option-card" id="cardB">
        <div class="option-body" id="bodyB"></div>
        <div class="option-label"><span>Option B</span><span class="sub" id="revealB"></span></div>
      </div>
    </div>

    <div class="controls">
      <div class="tags" id="tagsBox"></div>
      <input id="noteInput" class="note-input" type="text" placeholder="Optional quick note for iteration (e.g., 'cleaner hierarchy', 'typo in subtitle')" />
      <div class="vote-row">
        <button class="primary" data-choice="A">Option A wins <span class="kbd">1</span></button>
        <button data-choice="tie">Tie <span class="kbd">T</span></button>
        <button data-choice="both_weak">Both weak <span class="kbd">B</span></button>
        <button class="primary" data-choice="B">Option B wins <span class="kbd">2</span></button>
        <button data-choice="skip">Skip <span class="kbd">S</span></button>
      </div>
      <div class="footer-hint" id="statusHint">Votes persist immediately to votes.json. Click any image to zoom.</div>
    </div>
  </div>

  <div id="summaryView" class="summary-panel" style="display:none;"></div>
</main>

<div class="lightbox" id="lightbox"><img id="lightboxImg" alt="Zoomed preview" /></div>

<script>
let state = { title: "", pairs: [], votes: {}, idx: 0, showSummary: false, outFile: "" };

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function renderSide(el, item) {
  el.innerHTML = "";
  if (item.kind === "image" && item.asset_url) {
    const img = document.createElement("img");
    img.src = item.asset_url;
    img.alt = "Candidate visual";
    img.onclick = () => {
      document.getElementById("lightboxImg").src = item.asset_url;
      document.getElementById("lightbox").classList.add("open");
    };
    el.appendChild(img);
  } else if (item.kind === "html") {
    const ifr = document.createElement("iframe");
    ifr.sandbox = "allow-scripts allow-same-origin";
    if (item.iframe_url) ifr.src = item.iframe_url;
    else ifr.srcdoc = item.content || "";
    el.appendChild(ifr);
  } else if (item.kind === "code") {
    const pre = document.createElement("pre");
    pre.textContent = item.content || "";
    el.appendChild(pre);
  } else {
    const div = document.createElement("div");
    div.className = "text-box";
    div.textContent = item.content || "";
    el.appendChild(div);
  }
}

function renderCurrent() {
  const voteView = document.getElementById("voteView");
  const summaryView = document.getElementById("summaryView");
  const votedCount = Object.keys(state.votes).length;
  const pill = document.getElementById("progressPill");
  pill.textContent = `${votedCount} / ${state.pairs.length} voted`;
  pill.classList.toggle("done", state.pairs.length > 0 && votedCount === state.pairs.length);

  if (state.showSummary) {
    voteView.style.display = "none";
    summaryView.style.display = "block";
    document.getElementById("summaryBtn").textContent = "Back to Voting";
    loadSummary();
    return;
  }
  voteView.style.display = "block";
  summaryView.style.display = "none";
  document.getElementById("summaryBtn").textContent = "Reveal Summary";

  const p = state.pairs[state.idx];
  if (!p) return;
  document.getElementById("pairTitle").textContent = `${state.idx + 1}/${state.pairs.length} · ${p.title}`;
  document.getElementById("pairSubtitle").textContent = p.subtitle || state.title;
  document.getElementById("revealA").textContent = "";
  document.getElementById("revealB").textContent = "";

  renderSide(document.getElementById("bodyA"), p.A);
  renderSide(document.getElementById("bodyB"), p.B);

  const existing = state.votes[p.id] || { choice: null, tags: [], note: "" };
  const activeTags = new Set(existing.tags || []);
  const tagsBox = document.getElementById("tagsBox");
  tagsBox.innerHTML = "";
  for (const tag of p.tags) {
    const btn = document.createElement("button");
    btn.className = "tag" + (activeTags.has(tag) ? " active" : "");
    btn.textContent = tag;
    btn.onclick = () => btn.classList.toggle("active");
    tagsBox.appendChild(btn);
  }
  document.getElementById("noteInput").value = existing.note || "";

  document.getElementById("cardA").classList.toggle("picked", existing.choice === "A");
  document.getElementById("cardB").classList.toggle("picked", existing.choice === "B");
  document.querySelectorAll("[data-choice]").forEach(b => {
    b.classList.toggle("selected", b.dataset.choice === existing.choice);
  });
  document.getElementById("statusHint").textContent = `Saved live to ${state.outFile}. Click any image to zoom.`;
}

async function submitVote(choice) {
  const p = state.pairs[state.idx];
  if (!p) return;
  const tags = Array.from(document.querySelectorAll("#tagsBox .tag.active")).map(el => el.textContent);
  const note = document.getElementById("noteInput").value.trim();
  const res = await fetch("/api/vote", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ pair_id: p.id, choice, tags, note })
  });
  const data = await res.json();
  state.votes[p.id] = data.vote;
  if (state.idx < state.pairs.length - 1) {
    state.idx += 1;
  } else if (Object.keys(state.votes).length === state.pairs.length) {
    state.showSummary = true;
  }
  renderCurrent();
}

async function loadSummary() {
  const res = await fetch("/api/summary");
  const data = await res.json();
  const s = data.summary;
  const rows = Object.entries(s.by_variant || {})
    .sort((a, b) => (b[1].wins - a[1].wins) || (a[1].losses - b[1].losses))
    .map(([v, c]) => `<tr><td><strong>${escapeHtml(v)}</strong></td><td>${c.wins}</td><td>${c.losses}</td><td>${c.ties}</td><td>${c.both_weak}</td></tr>`)
    .join("");
  const tagRows = Object.entries(s.tag_counts || {})
    .map(([t, n]) => `<span class="pill" style="margin-right:6px;">${escapeHtml(t)}: ${n}</span>`)
    .join(" ");
  document.getElementById("summaryView").innerHTML = `
    <h2 style="margin-top:0;">Unblinded Summary (${s.voted_pairs} / ${s.total_pairs} voted)</h2>
    <p style="color:var(--muted);font-size:13px;">Saved to <code>${escapeHtml(state.outFile)}</code>.</p>
    <table>
      <thead><tr><th>Variant</th><th>Wins</th><th>Losses</th><th>Ties</th><th>Both Weak</th></tr></thead>
      <tbody>${rows || '<tr><td colspan="5">No votes yet.</td></tr>'}</tbody>
    </table>
    <div style="margin-top:16px;">${tagRows || '<span class="sub">No tags recorded.</span>'}</div>
    <div style="margin-top:20px;display:flex;align-items:center;gap:12px;">
      <button class="primary" id="finishBtn">Finish &amp; Send Votes</button>
      <span class="sub" id="finishStatus"></span>
    </div>
  `;
  const finBtn = document.getElementById("finishBtn");
  if (finBtn) {
    finBtn.onclick = async () => {
      finBtn.disabled = true;
      await fetch("/api/finish", { method: "POST" });
      document.getElementById("finishStatus").textContent = "Votes sent! You can close this tab and return to chat.";
    };
  }
}

document.querySelectorAll("[data-choice]").forEach(btn => {
  btn.onclick = () => submitVote(btn.dataset.choice);
});
document.getElementById("prevBtn").onclick = () => {
  state.showSummary = false;
  state.idx = Math.max(0, state.idx - 1);
  renderCurrent();
};
document.getElementById("nextBtn").onclick = () => {
  state.showSummary = false;
  state.idx = Math.min(state.pairs.length - 1, state.idx + 1);
  renderCurrent();
};
document.getElementById("summaryBtn").onclick = () => {
  state.showSummary = !state.showSummary;
  renderCurrent();
};
document.getElementById("lightbox").onclick = () => {
  document.getElementById("lightbox").classList.remove("open");
};

document.addEventListener("keydown", e => {
  if (document.activeElement && ["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) return;
  if (e.key === "Escape") document.getElementById("lightbox").classList.remove("open");
  if (state.showSummary) return;
  if (e.key === "1") submitVote("A");
  else if (e.key === "2") submitVote("B");
  else if (e.key.toLowerCase() === "t") submitVote("tie");
  else if (e.key.toLowerCase() === "b") submitVote("both_weak");
  else if (e.key.toLowerCase() === "s") submitVote("skip");
  else if (e.key === "ArrowLeft") { state.idx = Math.max(0, state.idx - 1); renderCurrent(); }
  else if (e.key === "ArrowRight") { state.idx = Math.min(state.pairs.length - 1, state.idx + 1); renderCurrent(); }
});

(async function init() {
  const res = await fetch("/api/manifest");
  const data = await res.json();
  state.title = data.title;
  state.pairs = data.pairs;
  state.votes = data.votes || {};
  state.outFile = data.out_file;
  const firstUnvoted = state.pairs.findIndex(p => !state.votes[p.id]);
  state.idx = firstUnvoted >= 0 ? firstUnvoted : 0;
  renderCurrent();
})();
</script>
</body>
</html>
"""


def make_handler(
    manifest: dict[str, Any],
    out_path: Path,
    state_lock: threading.Lock,
    done_path: Path | None = None,
    on_finish: Any = None,
):
    votes_doc = load_existing_votes(out_path)
    pairs_by_id = {p["id"]: p for p in manifest["pairs"]}

    def public_pairs() -> list[dict[str, Any]]:
        cleaned = []
        for p in manifest["pairs"]:
            cleaned.append(
                {
                    "id": p["id"],
                    "index": p["index"],
                    "title": p["title"],
                    "subtitle": p["subtitle"],
                    "kind": p["kind"],
                    "tags": p["tags"],
                    "A": {k: v for k, v in p["A"].items() if k != "variant"},
                    "B": {k: v for k, v in p["B"].items() if k != "variant"},
                }
            )
        return cleaned

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return  # Keep stdout clean

        def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            if path == "/" or path == "/index.html":
                body = INDEX_HTML.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/manifest":
                with state_lock:
                    self._send_json(
                        {
                            "title": manifest["title"],
                            "pairs": public_pairs(),
                            "votes": votes_doc["votes"],
                            "out_file": str(out_path.resolve()),
                        }
                    )
                return
            if path == "/api/summary":
                with state_lock:
                    summary = compute_summary(manifest["pairs"], votes_doc["votes"])
                    self._send_json({"summary": summary, "votes": votes_doc["votes"]})
                return
            if path.startswith("/assets/"):
                key = unquote(path[len("/assets/"):])
                asset_path = manifest["asset_map"].get(key)
                if not asset_path or not asset_path.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                ctype, _ = mimetypes.guess_type(str(asset_path))
                data = asset_path.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", ctype or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_error(HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/api/finish":
                with state_lock:
                    votes_doc["finished_at"] = datetime.now(timezone.utc).isoformat()
                    votes_doc["summary"] = compute_summary(manifest["pairs"], votes_doc["votes"])
                    out_path.parent.mkdir(parents=True, exist_ok=True)
                    out_path.write_text(json.dumps(votes_doc, ensure_ascii=False, indent=2), encoding="utf-8")
                    if done_path is not None:
                        done_path.parent.mkdir(parents=True, exist_ok=True)
                        done_path.write_text(votes_doc["finished_at"] + "\n", encoding="utf-8")
                self._send_json({"ok": True, "finished": True})
                if callable(on_finish):
                    threading.Timer(0.25, on_finish).start()
                return
            if parsed.path != "/api/vote":
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                body = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON"}, HTTPStatus.BAD_REQUEST)
                return

            pair_id = str(body.get("pair_id") or "")
            choice = str(body.get("choice") or "")
            if pair_id not in pairs_by_id or choice not in ("A", "B", "tie", "both_weak", "skip"):
                self._send_json({"error": "Invalid pair_id or choice"}, HTTPStatus.BAD_REQUEST)
                return

            pair = pairs_by_id[pair_id]
            winner_variant = None
            loser_variant = None
            if choice == "A":
                winner_variant = pair["A"]["variant"]
                loser_variant = pair["B"]["variant"]
            elif choice == "B":
                winner_variant = pair["B"]["variant"]
                loser_variant = pair["A"]["variant"]

            record = {
                "pair_id": pair_id,
                "title": pair["title"],
                "choice": choice,
                "winner_variant": winner_variant,
                "loser_variant": loser_variant,
                "variant_A": pair["A"]["variant"],
                "variant_B": pair["B"]["variant"],
                "tags": [str(t) for t in (body.get("tags") or [])],
                "note": str(body.get("note") or ""),
                "voted_at": datetime.now(timezone.utc).isoformat(),
            }

            with state_lock:
                votes_doc["votes"][pair_id] = record
                votes_doc["updated_at"] = record["voted_at"]
                votes_doc["title"] = manifest["title"]
                votes_doc["summary"] = compute_summary(manifest["pairs"], votes_doc["votes"])
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(json.dumps(votes_doc, ensure_ascii=False, indent=2), encoding="utf-8")

            self._send_json({"ok": True, "vote": record})

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description="Local blind A/B voting server")
    parser.add_argument("--manifest", required=True, help="Path to manifest.json")
    parser.add_argument("--out", required=True, help="Path to output votes.json")
    parser.add_argument("--done-file", default=None, help="Optional marker file written when user clicks Finish")
    parser.add_argument("--port", type=int, default=0, help="Port on 127.0.0.1 (0 = auto)")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic shuffle seed")
    parser.add_argument("--no-shuffle", action="store_true", help="Keep manifest A/B order")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    out_path = Path(args.out)
    done_path = Path(args.done_file) if args.done_file else None
    manifest = load_manifest(manifest_path, seed=args.seed, shuffle=not args.no_shuffle)

    lock = threading.Lock()
    server_holder: list[ThreadingHTTPServer] = []

    def stop_server() -> None:
        if server_holder:
            threading.Thread(target=server_holder[0].shutdown, daemon=True).start()

    server = ThreadingHTTPServer(
        ("127.0.0.1", args.port),
        make_handler(manifest, out_path, lock, done_path=done_path, on_finish=stop_server),
    )
    server_holder.append(server)
    actual_port = server.server_address[1]

    def handle_sig(_sig: int, _frame: Any) -> None:
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, handle_sig)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, handle_sig)

    print(f"READY http://127.0.0.1:{actual_port}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
