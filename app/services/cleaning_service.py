"""Application service: owns the current map for the lifetime of the process."""

from app.domain.map import Map


class CleaningService:
    def __init__(self) -> None:
        self._map: Map | None = None

    @property
    def current_map(self) -> Map | None:
        return self._map

    def load_map(self, new_map: Map) -> None:
        """Replace the current map; its tiles carry their own initial cleanliness."""
        self._map = new_map
