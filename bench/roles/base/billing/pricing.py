def price_units(tiers, already_used, qty):
    """Millicents for `qty` units that come after `already_used` units.

    `up_to` is the last unit number a tier covers (inclusive); null means no limit.
    """
    total, position, left = 0, already_used, qty
    for tier in tiers:
        if left == 0:
            break
        room = left if tier["up_to"] is None else max(0, tier["up_to"] - position)
        take = min(left, room)
        total += take * tier["unit_millicents"]
        position += take
        left -= take
    return total
