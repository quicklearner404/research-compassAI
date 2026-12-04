from datetime import UTC, datetime


def utcnow() -> datetime:
    """Current UTC time as a naive datetime (SQLite stores no timezone)."""
    return datetime.now(UTC).replace(tzinfo=None)
