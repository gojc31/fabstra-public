import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from .errors import BillingError


def parse(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)


def fmt(instant):
    return instant.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def period_bounds(period, tz):
    """UTC start (included) and end (excluded) of a local calendar month."""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", period):
        raise BillingError(f"bad period: {period}")
    year, month = map(int, period.split("-"))
    zone = ZoneInfo(tz)
    start = datetime(year, month, 1, tzinfo=zone)
    end = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=zone)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def period_of(instant, tz):
    return instant.astimezone(ZoneInfo(tz)).strftime("%Y-%m")
