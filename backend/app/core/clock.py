from datetime import date, datetime, timedelta, timezone


class DemoClock:
    """A fixed demo date with ordered synthetic event timestamps, never an RBI clock."""

    today = date(2026, 12, 20)
    base = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)

    def at(self, tick: int) -> datetime:
        # Keep events on the same demo day even during long test sessions.
        return self.base + timedelta(microseconds=tick)
