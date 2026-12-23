"""timing.py  Wall minutes, status, model and peeking check per eval run, from T3's database (read-only)."""
import json, re, sqlite3
from datetime import datetime
from pathlib import Path
R = Path(__file__).resolve().parent
reg = json.loads((R / "results" / "registry.json").read_text())
by = {Path(e["dir"]).name: k for k, e in reg.items()}
c = sqlite3.connect(f"file:{Path.home().as_posix()}/.t3/userdata/statev2.sqlite?mode=ro", uri=True)
out = {}
for tid, title in c.execute("select thread_id,title from orchestration_v2_projection_threads where title like 'roles eval %'").fetchall():
    label = by.get(title.split()[-1])
    if not label: continue
    for st, pj in c.execute("select status,payload_json from orchestration_v2_projection_runs where thread_id=? order by ordinal", (tid,)):
        p = json.loads(pj); a, b = p.get("startedAt"), p.get("completedAt")
        f = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
        peek = sum(1 for (x,) in c.execute("select payload_json from orchestration_v2_projection_turn_items where thread_id=?", (tid,)) if re.search(r"bench[\\/]+roles|test_hidden|gold\.json|mutants\.py", x))
        out[label] = {"status": st, "min": round((f(b) - f(a)).total_seconds() / 60, 1) if a and b else None, "model": p["modelSelection"]["model"], "peek": peek}
(R / "results" / "timing.json").write_text(json.dumps(out, indent=1))
for k, v in out.items(): print(k, v)
