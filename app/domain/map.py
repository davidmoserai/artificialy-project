"""The floor map the robot cleans: a rectangular grid of tiles."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.errors import InvalidMapError
from app.domain.geometry import Position


@dataclass(frozen=True, slots=True)
class Tile:
    """The initial state of one tile, as described by a map file."""

    walkable: bool
    dirty: bool = False


class Map:
    """A rectangular grid with fixed walkability and mutable cleanliness.

    Rows are indexed by y and columns by x, so ``tiles[y][x]`` is the tile at (x, y).
    """

    def __init__(self, tiles: Sequence[Sequence[Tile]]) -> None:
        if not tiles or not tiles[0]:
            raise InvalidMapError("A map needs at least one row and one column.")
        cols = len(tiles[0])
        if any(len(row) != cols for row in tiles):
            raise InvalidMapError("Every row of a map must have the same number of columns.")

        walkable: set[Position] = set()
        dirty: set[Position] = set()
        for y, row in enumerate(tiles):
            for x, tile in enumerate(row):
                position = Position(x, y)
                if tile.dirty and not tile.walkable:
                    raise InvalidMapError(f"Non-walkable tile at {position} cannot be dirty.")
                if tile.walkable:
                    walkable.add(position)
                if tile.dirty:
                    dirty.add(position)

        self._rows = len(tiles)
        self._cols = cols
        self._walkable = frozenset(walkable)
        self._dirty = dirty

    @property
    def rows(self) -> int:
        return self._rows

    @property
    def cols(self) -> int:
        return self._cols

    @property
    def walkable_tile_count(self) -> int:
        return len(self._walkable)

    def contains(self, position: Position) -> bool:
        return 0 <= position.x < self._cols and 0 <= position.y < self._rows

    def is_walkable(self, position: Position) -> bool:
        """Whether the robot may stand on this position. False outside the map."""
        return position in self._walkable

    def is_dirty(self, position: Position) -> bool:
        return position in self._dirty

    def clean(self, position: Position) -> None:
        if not self.is_walkable(position):
            raise ValueError(f"Only walkable tiles can be cleaned, got {position}.")
        self._dirty.discard(position)
