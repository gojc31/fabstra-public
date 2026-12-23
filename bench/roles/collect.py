"""collect.py  Refresh timing, then score every completed run that has no score yet, and print the table."""
import json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(R / "timing.py")], check=True, capture_output=True)
t = json.loads((R / "results/timing.json").read_text()); reg = json.loads((R / "results/registry.json").read_text())
F = R / "results/scores.jsonl"
load = lambda: {r["label"]: r for r in map(json.loads, F.read_text().splitlines())} if F.exists() else {}
todo = [l for l in t if t[l]["status"] == "completed" and l not in load()]
for q in (True, False):
    g = [l for l in todo if l.startswith("q-") == q]
    if g:
        r = subprocess.run([sys.executable, str(R / "score.py"), *g], capture_output=True, text=True)
        if r.returncode: print(r.stderr[-1500:])
s = load()
for l, v in t.items():
    x = {k: y for k, y in s.get(l, {}).items() if k not in ("label", "kind", "src") and y not in ([], {}, None)} if v["status"] == "completed" else ""
    left = [y[3:] for y in subprocess.run(["git", "-C", reg[l]["dir"], "status", "--porcelain"], capture_output=True, text=True).stdout.splitlines()]
    print(("* " if l in todo else "  ") + l, v["status"], v["min"], "PEEK" if v["peek"] else "", x if l in todo else "", left if l in todo else "")
