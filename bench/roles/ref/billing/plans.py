from . import clock


def segments(store, customer_id, start, end):
    """Split [start, end) into [(from, to, plan id or None)], one plan per segment."""
    plan = store.customer(customer_id).get("plan")
    changes = [
        (clock.parse(row["effective_at"]), index, row["plan"])
        for index, row in enumerate(store.rows("plan_changes"))
        if row["customer"] == customer_id
    ]
    changes.sort(key=lambda change: change[:2])
    out = []
    since = start
    for position, (at, _, new_plan) in enumerate(changes):
        if position + 1 < len(changes) and changes[position + 1][0] == at:
            continue  # a later row for the same instant wins
        if at >= end:
            break
        if at > start and new_plan != plan:
            if at > since:
                out.append((since, at, plan))
            since = at
        plan = new_plan
    out.append((since, end, plan))
    return out
