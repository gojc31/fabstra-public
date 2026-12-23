"""One test per set D bug, named after it. Also proves that no bug in the set hides another."""
from jobq.kv import KV
from jobq.queue import Queue
from test_hidden_helpers import Crash, drain, pause


def test_D1():
    for at in range(1, 40):
        kv = KV(); q = Queue(kv, max_attempts=1); q.enqueue("a", 1); l = q.claim(0); done = []
        pause(kv, at, lambda: q.claim(30), lambda: done.append(q.complete(l, 29))); q.claim(31)
        assert not (done == [True] and q.dead()), at


def test_D2():
    for at in range(1, 40):
        kv = KV(); q = Queue(kv); n = 0
        def hook(op, k):
            nonlocal n; n += 1
            if n == at: raise Crash
        kv.hook = hook
        try: q.enqueue("g", "x", "k")
        except Crash: pass
        kv.hook = None
        ran = drain(q); q.enqueue("g", "x", "k"); ran += drain(q)
        assert len(ran) == 1, at


def test_D3():
    for at in range(1, 40):
        kv = KV(); ids = []
        ids.append(pause(kv, at, lambda: Queue(kv).enqueue("g", 1, "k"), lambda: ids.append(Queue(kv).enqueue("g", 1, "k"))))
        assert len(set(ids)) == 1, at


def test_D5():
    for at in range(1, 40):
        kv = KV(); q = Queue(kv, max_attempts=1); q.enqueue("g", 1); b = q.enqueue("g", 2); l = q.claim(0); got = []
        pause(kv, at, lambda: q.fail(l, 1), lambda: got.append(q.claim(1)))
        if got and got[0]:
            assert got[0].job_id == b and q.complete(got[0], 2), at


def test_D6():
    q = Queue(KV()); q.enqueue("g", 1); q.enqueue("g", 2); a = q.claim(0); q.complete(a, 1); b = q.claim(1)
    assert not q.complete(a, 2) and q.complete(b, 2)
