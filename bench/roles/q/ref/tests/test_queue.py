from jobq.kv import KV
from jobq.queue import Queue


def test_one_job_from_start_to_end():
    q = Queue(KV())
    job = q.enqueue("g", {"n": 1})
    lease = q.claim(0)
    assert (lease.job_id, lease.group, lease.payload, lease.attempt, lease.expires_at) == (job, "g", {"n": 1}, 1, 30)
    assert q.claim(1) is None
    assert q.complete(lease, 2) is True
    assert q.claim(3) is None


def test_failed_job_is_retried():
    q = Queue(KV())
    q.enqueue("g", "x")
    assert q.fail(q.claim(0), 1) is True
    assert q.claim(1).attempt == 2
