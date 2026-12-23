class Crash(BaseException):
    pass


def drain(q, now=10 ** 6):
    out = []
    while (l := q.claim(now)) is not None:
        out.append(l); assert q.complete(l, now)
    return out


def pause(kv, at, call, meanwhile):
    """Run `call`; just before its store call number `at` (from 1), run `meanwhile` once."""
    n = 0
    def hook(op, key):
        nonlocal n; n += 1
        if n == at:
            kv.hook = None; meanwhile()
    kv.hook = hook
    try: return call()
    finally: kv.hook = None
