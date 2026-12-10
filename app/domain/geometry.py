"""Coordinates and movement on the map grid.

(0, 0) is the top-left tile; x grows east (right) and y grows south (down).
"""

from dataclasses import dataclass
from enum import StrEnum


class Direction(StrEnum):
    NORTH = "north"
    EAST = "east"
    SOUTH = "south"
    WEST = "west"

    @property
    def delta(self) -> tuple[int, int]:
        """The (dx, dy) change of a single step in this direction."""
        return _DELTAS[self]


_DELTAS: dict[Direction, tuple[int, int]] = {
    Direction.NORTH: (0, -1),
    Direction.EAST: (1, 0),
    Direction.SOUTH: (0, 1),
    Direction.WEST: (-1, 0),
}


@dataclass(frozen=True, slots=True)
class Position:
    x: int
    y: int

    def moved(self, direction: Direction) -> "Position":
        """The neighbouring position one step away. Bounds are the map's concern."""
        dx, dy = direction.delta
        return Position(self.x + dx, self.y + dy)
