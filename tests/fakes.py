"""Test doubles shared across test layers."""

from collections.abc import Iterator
from datetime import datetime


class FakeClock:
    """Returns the given instants in order, one per call."""

    def __init__(self, *instants: datetime) -> None:
        self._instants: Iterator[datetime] = iter(instants)

    def __call__(self) -> datetime:
        return next(self._instants)
