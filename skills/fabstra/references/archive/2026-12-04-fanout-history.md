# fanout.md history

Moved word for word out of fanout.md on 2026-12-04. Nothing here changes what a run does.

## Build waves

A **wave** is the set of builder tasks launched together in one message. Plan a real build as waves of **3-4 builders**: on 2026-09-19..10-03, 82% of fabstra launches sent one agent and 44% of sessions never ran two at once, so builds ran as one long chain.

## Audit fan-out

One seat over a whole site or dashboard is the slow path: on 2026-10-03 a single designer polish audit took 20.9 min, a single Sol review hit its 30-turn cap at 23 min on a 20k-line diff, and a single designer camera audit took 45.3 min. Seats over disjoint slices run in parallel, so wall-clock is the slowest slice, not the sum.

## Browser seats

- Browser seats each run their own daemon: `BU_NAME=<slice>` on every browser-harness call, open new tabs only, close only their own tabs. On 2026-10-03 builders sharing the default daemon moved each other's tabs.
