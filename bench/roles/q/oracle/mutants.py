F = "jobq/queue.py"
SETS = {"C": {
 "C1-dead-before-lease-ended": (F, "            self.kv.cas(f\"group/{g}\", state, {**state, \"until\": None, \"token\": None})\n            return\n", "            pass\n"),
 "C2-claim-ignores-duplicate-entry": (F, "self._settle(g, job[\"key\"], head) != head:", "(self.kv.get(f\"key/{g}/{q(job['key'])}\") or {\"n\": head})[\"n\"] != head:"),
 "C3-tail-moved-first": (F, "        n = self.kv.get(f\"group/{g}\")[\"tail\"]\n", "        n = self.kv.get(f\"group/{g}\")[\"tail\"]\n        self._move_tail(g, n + 1)\n"),
 "C4-expiry-edge": (F, "or now >= state[\"until\"]", "or now > state[\"until\"]"),
 "C5-key-reserved-before-append": (F, "        n = self._append(g, {\"payload\": payload, \"key\": key})\n        if key is not None:\n            n = self._settle(g, key, n)\n", "        if key is not None:\n            self._settle(g, key, self.kv.get(f\"group/{g}\")[\"tail\"])\n        n = self._append(g, {\"payload\": payload, \"key\": key})\n        if key is not None:\n            n = self._settle(g, key, n)\n"),
 "C6-dead-only-at-next-claim": (F, "        if lease.attempt >= self.max_attempts:\n", "        if lease.attempt > self.max_attempts:\n"),
 "C7-tail-hint-lost": (F, "\"tail\": max(state[\"tail\"], head)}", "\"tail\": head}"),
 "C8-failed-lease-still-usable": (F, "lambda state: {**state, \"until\": None, \"token\": None})", "lambda state: {**state, \"until\": now})"),
 "C9-names-not-quoted": (F, "    return quote(text, safe=\"\")", "    return quote(text, safe=\"/\")"),
 "C10-head-moved-before-dead-row": (F, "        self.kv.cas(f\"dead/{g}/{state['head']}\", None, {})\n        self.kv.cas(f\"group/{g}\", state, self._next(state))\n", "        if self.kv.cas(f\"group/{g}\", state, self._next(state)):\n            self.kv.cas(f\"dead/{g}/{state['head']}\", None, {})\n"),
}}
C = SETS["C"]
SETS["D"] = {
 "D1-dead-before-lease-ended": C["C1-dead-before-lease-ended"],
 "D2-claim-ignores-duplicate-entry": C["C2-claim-ignores-duplicate-entry"],
 "D3-racing-key-returns-own-id": (F, "            n = self._settle(g, key, n)\n", "            self._settle(g, key, n)\n"),
 "D5-late-fail-buries-the-next-job": (F, "if f\"{g}/{state['head']}\" == lease.job_id and state[\"attempt\"]", "if state[\"attempt\"]"),
 "D6-lease-matched-by-attempt-only": (F, "state is None or state[\"token\"] != lease.token or", "state is None or state[\"token\"] is None or state[\"attempt\"] != lease.attempt or"),
}
