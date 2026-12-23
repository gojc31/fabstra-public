from dataclasses import dataclass


@dataclass(frozen=True)
class Lease:
    job_id: str
    group: str
    payload: object
    attempt: int      # 1 for the first claim of a job
    expires_at: int
    token: str


class Queue:
    def __init__(self, kv, lease_seconds=30, max_attempts=3):
        self.kv = kv
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts

    def enqueue(self, group, payload, key=None):
        raise NotImplementedError

    def claim(self, now):
        raise NotImplementedError

    def complete(self, lease, now):
        raise NotImplementedError

    def fail(self, lease, now):
        raise NotImplementedError

    def dead(self):
        raise NotImplementedError
