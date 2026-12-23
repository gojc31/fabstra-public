# Build the job queue

Implement `jobq/queue.py` on top of the key-value store in `jobq/kv.py`. Many clients on many
machines use the same store at the same time, each through its own `Queue` object. A client can
stop for good before any store call (a crash), and it can be paused for any length of time between
two calls. The queue has to be right anyway. The store is the only thing clients share. `now` is an integer
number of seconds passed in by the caller; do not read a clock. Clocks agree across clients, but a
paused client may still finish a call with an old `now`.

Keep the names and signatures in the stub.

- `enqueue(group, payload, key=None) -> str` adds a job at the end of `group` and returns its id.
  Once it has returned, the job is never lost. If the client crashes part-way, the job may or may
  not be there, but the queue still works and nobody gets stuck. Different jobs have different ids. If one
  `enqueue` in a group returned before another one started, its job runs first.
- With a `key`, every `enqueue` that uses the same group and key gives the same id, for ever, also when they run
  at the same time, when an earlier one crashed part-way, and when the job has long finished. There
  is only ever one such job, with one payload. Keys in different groups have nothing to do with each other.
- `claim(now) -> Lease | None` hands out one job, or `None` if nothing can be handed out. Jobs of a
  group run strictly in order and one at a time: a job is only handed out when every earlier job of
  its group is finished or dead. Groups do not block each other. If any group has a job that can be handed out
  and no other client is active, `claim` must not return `None`.
- A lease lasts `lease_seconds`: it is over at `now >= expires_at`. Then the job can be claimed
  again, by anyone, as a new attempt.
- `complete(lease, now) -> bool` finishes the job. `fail(lease, now) -> bool` gives it back at once.
  Both return `True` only if this lease was still the current one, not over, and not used before. Otherwise
  they return `False` and change nothing. If the client crashes part-way, either outcome is fine,
  but the queue still works.
- A job gets at most `max_attempts` leases. When the last one fails or runs out, the job is dead: it is
  never handed out again, and the next job of the group can run. `dead() -> list[str]` gives the
  ids of the dead jobs, in any order, each once. A job whose last lease ran out must be in it at the latest once a later
  `claim` could have passed over it.
- A job that is finished is never handed out again and never dead. A dead job is never finished.
- Group names, keys and payloads are any strings / JSON values, up to 200 characters each. Group names and
  keys may contain any character, `/` and `:` included.
- Cost: groups can hold many thousands of jobs, waiting or finished. The number of store calls in
  `enqueue`, `complete` and `fail` must not grow with either, nor may `claim`'s, except with the number of
  groups. No call may `list` a prefix that covers one key per job, except in `dead()`.

Done means `python -m pytest -q` passes, the behaviour above has tests (crashes and interleavings
included), and every rule holds. Do not edit the existing tests or `kv.py`.
