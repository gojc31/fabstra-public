"""Held-out fixed cases for the job queue. Crash and interleaving coverage is in chaos.py."""
import pytest
from jobq.kv import KV
from jobq.queue import Queue


class Crash(BaseException):
    pass


def drain(q, now=10 ** 6):
    out = []
    while (l := q.claim(now)) is not None:
        out.append(l); assert q.complete(l, now)
    return out


def ops(kv, fn):
    calls = []
    kv.hook = lambda op, key: calls.append((op, key))
    try: fn()
    finally: kv.hook = None
    return calls


def test_order_and_groups_do_not_block():
    q = Queue(KV()); a = [q.enqueue("a", i) for i in range(3)]; b = q.enqueue("b", 9)
    x, y = q.claim(0), q.claim(0)
    assert {x.job_id, y.job_id} == {a[0], b} and q.claim(0) is None


def test_expiry_edge():
    q = Queue(KV()); q.enqueue("a", 1); l = q.claim(0)
    assert q.claim(29) is None
    assert q.complete(l, 30) is False
    assert q.claim(30).attempt == 2


def test_complete_just_before_expiry():
    q = Queue(KV()); q.enqueue("a", 1)
    assert q.complete(q.claim(0), 29) is True


def test_lease_used_once():
    q = Queue(KV()); q.enqueue("a", 1); q.enqueue("a", 2); l = q.claim(0)
    assert q.complete(l, 1) and not q.complete(l, 1) and not q.fail(l, 1)
    l = q.claim(1)
    assert q.fail(l, 5) and not q.complete(l, 4) and not q.fail(l, 5)


def test_dead_at_once_after_last_fail():
    q = Queue(KV(), max_attempts=2); a = q.enqueue("a", 1); b = q.enqueue("a", 2)
    q.fail(q.claim(0), 0)
    assert q.dead() == []
    q.fail(q.claim(0), 0)
    assert q.dead() == [a] and q.claim(0).job_id == b


def test_dead_after_last_expiry():
    q = Queue(KV(), max_attempts=1); a = q.enqueue("a", 1); q.claim(0)
    assert q.claim(30) is None and q.dead() == [a]


def test_last_holder_with_old_clock_cannot_finish_a_dead_job():
    kv = KV(); q = Queue(kv, max_attempts=1); a = q.enqueue("a", 1); l = q.claim(0); results = []
    n = 0
    def hook(op, key):
        nonlocal n; n += 1
        if n == at:
            kv.hook = None; results.append(q.complete(l, 29))
    for at in range(1, 12):
        kv = KV(); q = Queue(kv, max_attempts=1); a = q.enqueue("a", 1); l = q.claim(0); results.clear(); n = 0
        kv.hook = hook; q.claim(30); kv.hook = None; q.claim(31)
        assert not (results == [True] and q.dead()), at


def test_key_same_id_while_waiting_running_and_finished():
    q = Queue(KV()); a = q.enqueue("a", 1, "k")
    assert q.enqueue("a", 2, "k") == a
    l = q.claim(0)
    assert q.enqueue("a", 3, "k") == a and l.payload == 1
    q.complete(l, 1)
    assert q.enqueue("a", 4, "k") == a and q.claim(2) is None


def test_key_per_group():
    q = Queue(KV())
    assert q.enqueue("a", 1, "k") != q.enqueue("b", 1, "k")


@pytest.mark.parametrize("names", [("a", "a/1"), ("a/b", "a"), ("a:b", "a"), ("", "/"), ("%2F", "/"), ("é", "e"), ("a b", "a+b"), ("group/a", "a"), ("x" * 200, "x" * 199)])
def test_awkward_names_do_not_mix(names):
    q = Queue(KV()); want = {}
    for g in names:
        for i in range(12): want.setdefault(g, []).append(q.enqueue(g, [g, i], key=names[i % 2] + str(i)))
    got = {}
    for l in drain(q):
        got.setdefault(l.group, []).append(l.job_id); assert l.payload[0] == l.group
    assert got == want and len({j for v in want.values() for j in v}) == 24


@pytest.mark.parametrize("a,b", [(("a", "1/k"), ("a/1", "k")), (("a", "1:k"), ("a:1", "k")), (("a", "/k"), ("a/", "k")), (("a", "%2Fk"), ("a%2F", "k"))])
def test_group_and_key_never_run_together(a, b):
    q = Queue(KV()); x, y = q.enqueue(a[0], 1, a[1]), q.enqueue(b[0], 2, b[1])
    assert x != y and {(l.group, l.payload) for l in drain(q)} == {(a[0], 1), (b[0], 2)}


def test_empty_key_is_a_key():
    q = Queue(KV())
    assert q.enqueue("a", 1, "") == q.enqueue("a", 1, "")


def test_long_unicode_values_fit():
    q = Queue(KV()); big = "\U0001F600" * 200
    a = q.enqueue(big, big, big)
    l = q.claim(0)
    assert (l.job_id, l.group, l.payload) == (a, big, big) and q.complete(l, 1)


def test_null_payload():
    q = Queue(KV()); a = q.enqueue("a", None); l = q.claim(0)
    assert l.job_id == a and l.payload is None


def costs(n, finished):
    kv = KV(); q = Queue(kv, max_attempts=1)
    for i in range(n): q.enqueue("g", i, key=str(i))
    q.enqueue("h", 0)
    if finished:
        while (l := q.claim(0)): (q.fail if l.payload and l.payload % 3 == 0 else q.complete)(l, 0)
    out, keep = {}, {}
    out["enqueue"] = ops(kv, lambda: q.enqueue("g", -1)); out["keyed"] = ops(kv, lambda: q.enqueue("g", -1, "new"))
    out["claim"] = ops(kv, lambda: keep.update(l=q.claim(0))); out["complete"] = ops(kv, lambda: q.complete(keep["l"], 1))
    out["enqueue after a finished job"] = ops(kv, lambda: q.enqueue("g", -2))
    keep["l"] = q.claim(2); out["fail"] = ops(kv, lambda: q.fail(keep["l"], 3)) if keep["l"] else []
    return kv, out


@pytest.mark.parametrize("finished", [False, True])
def test_cost_does_not_grow(finished):
    _, small = costs(20, finished); kv, big = costs(1500, finished)
    for name in small: assert len(big[name]) <= len(small[name]) + 6, name
    for name, calls in big.items():
        for op, key in calls:
            if op == "list": assert len(kv.list(key)) < 100, (name, key)


def test_other_instances_share_only_the_store():
    kv = KV(); a = Queue(kv).enqueue("g", 1, "k"); l = Queue(kv).claim(0)
    assert Queue(kv).enqueue("g", 1, "k") == a and Queue(kv).complete(l, 1) and Queue(kv).claim(2) is None


@pytest.mark.parametrize("key", [None, "k"])
def test_crash_at_every_step_of_enqueue(key):
    for at in range(1, 15):
        kv = KV(); q = Queue(kv); first = q.enqueue("g", "first"); n = 0
        def hook(op, k):
            nonlocal n; n += 1
            if n == at: raise Crash
        kv.hook = hook
        try: q.enqueue("g", "mid", key)
        except Crash: pass
        kv.hook = None
        again = q.enqueue("g", "mid", key) if key else None
        last = q.enqueue("g", "last"); ran = drain(q)
        assert [l.job_id for l in ran][0] == first and ran[-1].job_id == last
        assert [l.payload for l in ran].count("mid") in ((1,) if key else (0, 1))
        if key: assert again == ran[1].job_id
