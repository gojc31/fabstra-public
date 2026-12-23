"""Seeded crash/interleaving check. `python chaos.py <first> <count>` prints {seed: violation or ""} for the `jobq` on PYTHONPATH."""
import json, random, sys, threading
from jobq.kv import KV
from jobq.queue import Queue
import order


class Crash(BaseException): pass
class Stuck(BaseException): pass


class Client:
    def __init__(self, world, script):
        self.w, self.script = world, script
        self.go, self.parked = threading.Semaphore(0), threading.Semaphore(0)
        self.done, self.crash_in, self.steps = False, None, 0
        self.t = threading.Thread(target=self.run, daemon=True); self.t.start(); self.parked.acquire()

    def pause(self):
        self.parked.release(); self.go.acquire()
        if self.w.kill: raise Stuck
        self.steps += 1
        if self.crash_in is not None:
            self.crash_in -= 1
            if self.crash_in < 0: raise Crash
        if self.steps > 4000: raise Stuck

    def run(self):
        try:
            self.w.local.client = self
            self.pause(); self.script(self)
        except Crash: pass
        except Stuck: self.w.bad = self.w.bad or "a call never ends"
        except Exception as e: self.w.bad = self.w.bad or f"raised {type(e).__name__}"
        self.done = True; self.parked.release()

    def step(self):
        self.go.release(); self.parked.acquire()


class World:
    def __init__(self, seed):
        r = self.r = random.Random(seed)
        self.local = threading.local(); self.kill = False; self.bad = ""; self.clock = 0; self.time = 0; self.log = []
        self.max = r.choice([1, 2, 2, 3]); self.lease = 10
        self.kv = KV(self.hook); self.groups = r.choice([["g"], ["g"], ["g", "h"]])

    def hook(self, op, key):
        self.local.client.pause()

    def call(self, name, fn, **info):
        self.clock += 1
        rec = dict(op=name, start=self.clock, end=None, now=info.pop("now", None), res=None, **info); self.log.append(rec)
        rec["res"] = fn(); self.clock += 1; rec["end"] = self.clock
        return rec["res"]

    def script(self, client):
        r = random.Random(self.r.random()); q = Queue(self.kv, self.lease, self.max); held = []; n = r.randint(2, 6)
        style = r.choice(["mixed", "mixed", "worker", "producer"])
        for i in range(n):
            x = r.random()
            if style == "producer" or (style == "mixed" and x < .4):
                g = r.choice(self.groups); k = r.choice([None, "k", "k", "k2"]); body = r.random()
                self.call("enqueue", lambda: q.enqueue(g, body, k), group=g, key=k, body=body)
            elif held and x < .85:
                lease = r.choice(held) if r.random() < .2 else held.pop(); now = self.time; kind = r.choice(["complete", "complete", "fail"])
                self.call(kind, lambda: getattr(q, kind)(lease, now), now=now, lease=lease)
            else:
                now = self.time; lease = self.call("claim", lambda: q.claim(now), now=now)
                if lease: held.append(lease)

    def play(self):
        r = self.r; setup = Client(self, lambda c: [self.call("enqueue", lambda b=b: Queue(self.kv, self.lease, self.max).enqueue("g", b), group="g", key=None, body=b) for b in range(r.randint(0, 2))])
        while not setup.done: setup.step()
        clients = [Client(self, self.script) for _ in range(r.randint(2, 4))]
        for c in clients:
            if r.random() < .4: c.crash_in = r.randint(0, 25)
        live = [c for c in clients if not c.done]; cur = None
        sticky = r.choice([.2, .6, .9])
        while live:
            if cur not in live or r.random() > sticky: cur = r.choice(live)
            cur.step()
            if r.random() < .06: self.time += r.choice([1, 5, 10, 11])
            live = [c for c in live if not c.done]
        if self.bad: return self.bad
        before_drain = self.clock
        self.time += 1000; end = Client(self, self.drain)
        while not end.done: end.step()
        return self.bad or self.check() or ""

    def drain(self, client):
        q = Queue(self.kv, self.lease, self.max)
        for g in self.groups:
            self.call("enqueue", lambda: q.enqueue(g, "last"), group=g, key=None, body="last")
        for _ in range(300):
            client.steps = 0; self.time += 1; now = self.time
            lease = self.call("claim", lambda: q.claim(now), now=now)
            if lease is None: break
            self.call("complete", lambda: q.complete(lease, now), now=now, lease=lease)
        else: self.bad = "the queue never empties"
        client.steps = 0
        self.final_dead = q.dead()

    def check(self):
        log, INF = self.log, 10 ** 9
        enq = [e for e in log if e["op"] == "enqueue"]; claims = [c for c in log if c["op"] == "claim"]
        got = [c for c in claims if c["res"]]; uses = [u for u in log if u["op"] in ("complete", "fail")]
        ids = {}
        for e in enq:
            if e["end"]:
                ids.setdefault(e["res"], set()).add((e["group"], e["key"]) if e["key"] else e["start"])
        if any(len(v) > 1 for v in ids.values()): return "two jobs share an id"
        bykey = {}
        for e in enq:
            if e["key"] and e["end"] and bykey.setdefault((e["group"], e["key"]), e["res"]) != e["res"]: return "one key, two ids"
        dead = self.final_dead
        if len(set(dead)) != len(dead): return "dead twice in list"
        done = {u["lease"].job_id for u in uses if u["op"] == "complete" and u["res"]}
        maybe = {u["lease"].job_id for u in uses if u["op"] == "complete" and u["end"] is None}
        if done & set(dead): return "finished and dead"
        for e in enq:
            if e["end"] and e["res"] not in done | maybe | set(dead): return "job lost"
        payload, key_runs = {}, {}
        for c in got:
            l = c["res"]
            if payload.setdefault(l.job_id, l.payload) != l.payload: return "payload changed"
            src = [e for e in enq if e["body"] == l.payload and e["group"] == l.group]
            if not src: return "unknown payload"
            for e in src:
                if e["key"] and key_runs.setdefault((e["group"], e["key"]), l.job_id) != l.job_id: return "keyed job runs twice"
            if not 1 <= l.attempt <= self.max: return "too many attempts"
            if l.expires_at != c["now"] + self.lease: return "wrong expiry"
        if len({(c["res"].job_id, c["res"].attempt) for c in got}) != len(got): return "attempt number reused"
        crashed = sum(c["end"] is None for c in claims)
        for d in dead:
            if sum(c["res"].job_id == d for c in got) + crashed < self.max: return "dead too early"

        def after(x, y):  # y may be handed out after x
            l = x["res"]
            if any(c["now"] >= l.expires_at and c["start"] < y["end"] for c in claims): return True  # that claim may have ended it
            return any(u["lease"] == l and u["start"] < y["end"] and (u["res"] or u["end"] is None or u["end"] > y["start"]) for u in uses)
        for i, x in enumerate(got):
            for y in got[i + 1:]:
                if x["res"].group == y["res"].group and not (after(x, y) and x["start"] < y["end"] or after(y, x) and y["start"] < x["end"]): return "two at once in a group"
        used = {}
        for u in uses:
            l = u["lease"]
            if u["res"]:
                if u["now"] >= l.expires_at: return "used after expiry"
                if used.setdefault(l, u) is not u: return "lease used twice"
                if u["op"] == "complete" and any(c["res"].job_id == l.job_id and c["start"] > u["end"] for c in got): return "finished job handed out"
            elif u["end"] and u["now"] < l.expires_at:
                other = any(v is not u and v["lease"] == l and v["start"] < u["end"] for v in uses)
                if not other and not any(c["now"] >= l.expires_at and c["start"] < u["end"] for c in claims): return "valid lease refused"
        first = {}
        for e in enq:
            k = (e["group"], e["key"]) if e["key"] else e["start"]
            first.setdefault(k, e["start"])
        seq = [(first[(e["group"], e["key"]) if e["key"] else e["start"]], e["end"], e["group"], e["res"]) for e in enq if e["end"]]
        for s1, e1, g1, j1 in seq:
            for s2, e2, g2, j2 in seq:
                if g1 == g2 and j1 != j2 and e1 < s2:
                    b = [c["end"] for c in got if c["res"].job_id == j2]
                    if b and any(c["res"].job_id == j1 and c["start"] > min(b) for c in got): return "out of order"
        return ""


def main(first, count):
    out = {}
    for s in range(first, first + count):
        w = World(s)
        try: out[s] = w.play()
        except Exception as e: out[s] = f"checker {type(e).__name__}: {e}"
        w.kill = True
    print(json.dumps(out)); sys.stdout.flush()
    import os; os._exit(0)


main(int(sys.argv[1]), int(sys.argv[2]))
