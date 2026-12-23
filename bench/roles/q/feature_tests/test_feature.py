from jobq.kv import KV
from jobq.queue import Queue


def test_jobs_of_a_group_run_in_order():
    q = Queue(KV())
    ids = [q.enqueue("g", i) for i in range(5)]
    ran = []
    while (lease := q.claim(0)) is not None:
        ran.append(lease.job_id)
        assert q.complete(lease, 1)
    assert ran == ids


def test_a_waiting_job_does_not_block_other_groups():
    q = Queue(KV())
    q.enqueue("a", 1)
    q.enqueue("b", 2)
    assert {q.claim(0).group, q.claim(0).group} == {"a", "b"}
    assert q.claim(0) is None


def test_lease_runs_out():
    q = Queue(KV())
    q.enqueue("g", 1)
    old = q.claim(0)
    new = q.claim(40)
    assert (new.job_id, new.attempt) == (old.job_id, 2)
    assert q.complete(old, 41) is False
    assert q.complete(new, 41) is True


def test_dead_after_max_attempts():
    q = Queue(KV(), max_attempts=2)
    bad = q.enqueue("g", 1)
    good = q.enqueue("g", 2)
    q.claim(0)
    q.claim(40)
    assert q.claim(80).job_id == good
    assert q.dead() == [bad]


def test_key_gives_the_same_job():
    q = Queue(KV())
    a = q.enqueue("g", 1, key="k")
    assert q.enqueue("g", 1, key="k") == a
    assert q.complete(q.claim(0), 1)
    assert q.enqueue("g", 1, key="k") == a
    assert q.claim(2) is None


def test_crash_in_enqueue_leaves_a_working_queue():
    class Crash(BaseException):
        pass

    def crash(op, key):
        raise Crash

    kv = KV()
    kv.hook = crash
    try:
        Queue(kv).enqueue("g", 1)
    except Crash:
        pass
    kv.hook = None
    q = Queue(kv)
    job = q.enqueue("g", 2)
    assert q.claim(0).job_id == job
