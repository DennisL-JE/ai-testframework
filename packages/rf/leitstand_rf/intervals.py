"""Dauern in UTC. Überlappungen innerhalb einer Messung nur einmal abziehen."""

from datetime import UTC, timedelta
from zoneinfo import ZoneInfo


def elapsed(start, end, waits):
    if any(not point.tzinfo for point in (start, end)):
        raise ValueError("Zeitzone fehlt")
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    if end < start:
        raise ValueError("Messintervall rückwärts")
    cursor = start
    delay = timedelta()
    for left, right in sorted((a.astimezone(UTC), b.astimezone(UTC)) for a, b in waits):
        if right < left:
            raise ValueError("Warteintervall rückwärts")
        overlap = min(right, end) - max(cursor, left)
        if overlap > timedelta():
            delay += overlap
            cursor = right
    return end - start, delay, end - start - delay


def export(instant, zone):
    if not instant.tzinfo:
        raise ValueError("Zeitzone fehlt")
    return instant.astimezone(ZoneInfo(zone)).isoformat()
