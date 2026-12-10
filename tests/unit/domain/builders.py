"""Readable map construction for domain tests, independent of any file parser."""

from app.domain.map import Map, Tile

_LEGEND = {
    "o": Tile(walkable=True, dirty=True),
    ".": Tile(walkable=True, dirty=False),
    "x": Tile(walkable=False),
}


def build_map(*rows: str) -> Map:
    """Build a map from rows of 'o' (dirty floor), '.' (clean floor) and 'x' (wall)."""
    return Map([[_LEGEND[char] for char in row] for row in rows])
