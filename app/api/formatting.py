"""Wire formats shared by every representation of a session (JSON report and CSV history)."""

from datetime import UTC, datetime
from typing import Annotated

from pydantic import PlainSerializer


def format_timestamp(instant: datetime) -> str:
    """RFC 3339 in UTC with millisecond precision, e.g. ``2026-07-11T09:30:00.012Z``."""
    utc = instant.astimezone(UTC).replace(tzinfo=None)
    return utc.isoformat(timespec="milliseconds") + "Z"


Timestamp = Annotated[datetime, PlainSerializer(format_timestamp, return_type=str)]
