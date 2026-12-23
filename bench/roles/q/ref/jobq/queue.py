"""Layout: every group is an append-only log.

group/<g>        {"head", "tail", "attempt", "until", "token"}   `tail` is only a hint: a slot is taken when job/<g>/<n> exists.
job/<g>/<n>      {"payload", "key"}
key/<g>/<k>      {"n"}   the one log entry that counts for this key; other entries with the key are skipped
dead/<g>/<n>     {}      written before `head` moves past a dead job
<g> and <k> are percent-quoted, so they cannot contain "/".
"""
import uuid
from dataclasses import dataclass
from urllib.parse import quote, unquote


@dataclass(frozen=True)
class Lease:
    job_id: str
    group: str
    payload: object
    attempt: int      # 1 for the first claim of a job
    expires_at: int
    token: str


NEW_GROUP = {"head": 0, "tail": 0, "attempt": 0, "until": None, "token": None}


def q(text):
    return quote(text, safe="")


class Queue:
    def __init__(self, kv, lease_seconds=30, max_attempts=3):
        self.kv = kv
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts

    def enqueue(self, group, payload, key=None):
        g = q(group)
        if key is not None:
            known = self.kv.get(f"key/{g}/{q(key)}")
            if known:
                return f"{g}/{known['n']}"
        self.kv.cas(f"group/{g}", None, NEW_GROUP)
        n = self._append(g, {"payload": payload, "key": key})
        if key is not None:
            n = self._settle(g, key, n)
        return f"{g}/{n}"

    def _append(self, g, job):
        n = self.kv.get(f"group/{g}")["tail"]
        while not self.kv.cas(f"job/{g}/{n}", None, job):
            n += 1
            self._move_tail(g, n)
        self._move_tail(g, n + 1)
        return n

    def _move_tail(self, g, n):
        while True:
            state = self.kv.get(f"group/{g}")
            if state["tail"] >= n or self.kv.cas(f"group/{g}", state, {**state, "tail": n}):
                return

    def _settle(self, g, key, n):
        """Make log entry `n` the one for `key` unless another entry already is. Returns the winner."""
        self.kv.cas(f"key/{g}/{q(key)}", None, {"n": n})
        return self.kv.get(f"key/{g}/{q(key)}")["n"]

    def claim(self, now):
        for name in self.kv.list("group/"):
            lease = self._claim_in(name.removeprefix("group/"), now)
            if lease:
                return lease
        return None

    def _claim_in(self, g, now):
        while True:
            state = self.kv.get(f"group/{g}")
            if state["token"] and now < state["until"]:
                return None
            head = state["head"]
            job = self.kv.get(f"job/{g}/{head}")
            if job is None:
                return None
            if job["key"] is not None and self._settle(g, job["key"], head) != head:
                self.kv.cas(f"group/{g}", state, self._next(state))
                continue
            if state["attempt"] >= self.max_attempts:
                self._bury(g, state)
                continue
            token = uuid.uuid4().hex
            new = {**state, "attempt": state["attempt"] + 1, "until": now + self.lease_seconds, "token": token}
            if self.kv.cas(f"group/{g}", state, new):
                return Lease(f"{g}/{head}", unquote(g), job["payload"], new["attempt"], new["until"], token)

    @staticmethod
    def _next(state):
        head = state["head"] + 1
        return {**NEW_GROUP, "head": head, "tail": max(state["tail"], head)}

    def _bury(self, g, state):
        if state["token"]:
            # Take the lease away first: its holder may still be finishing with an older `now`.
            self.kv.cas(f"group/{g}", state, {**state, "until": None, "token": None})
            return
        self.kv.cas(f"dead/{g}/{state['head']}", None, {})
        self.kv.cas(f"group/{g}", state, self._next(state))

    def _use(self, lease, now, change):
        g = q(lease.group)
        while True:
            state = self.kv.get(f"group/{g}")
            if state is None or state["token"] != lease.token or now >= state["until"]:
                return False
            if self.kv.cas(f"group/{g}", state, change(state)):
                return True

    def complete(self, lease, now):
        return self._use(lease, now, self._next)

    def fail(self, lease, now):
        if not self._use(lease, now, lambda state: {**state, "until": None, "token": None}):
            return False
        if lease.attempt >= self.max_attempts:
            g = q(lease.group)
            state = self.kv.get(f"group/{g}")
            if f"{g}/{state['head']}" == lease.job_id and state["attempt"] >= self.max_attempts:
                self._bury(g, state)
        return True

    def dead(self):
        return [name.removeprefix("dead/") for name in self.kv.list("dead/")]
