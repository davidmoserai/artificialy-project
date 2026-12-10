from datetime import UTC, datetime, timedelta, timezone

from app.api.formatting import format_timestamp


def test_formats_utc_with_z_suffix_and_milliseconds() -> None:
    instant = datetime(2026, 7, 11, 9, 30, 0, 12_000, tzinfo=UTC)

    assert format_timestamp(instant) == "2026-07-11T09:30:00.012Z"


def test_always_shows_three_fractional_digits() -> None:
    instant = datetime(2026, 7, 11, 9, 30, 0, tzinfo=UTC)

    assert format_timestamp(instant) == "2026-07-11T09:30:00.000Z"


def test_converts_other_offsets_to_utc() -> None:
    instant = datetime(2026, 7, 11, 11, 30, tzinfo=timezone(timedelta(hours=2)))

    assert format_timestamp(instant) == "2026-07-11T09:30:00.000Z"


def test_output_parses_back_to_the_same_instant() -> None:
    instant = datetime(2026, 12, 31, 23, 59, 59, 999_000, tzinfo=UTC)

    assert datetime.fromisoformat(format_timestamp(instant)) == instant
