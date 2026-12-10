"""Parse the JSON map format: declared dimensions plus exactly one tile per coordinate."""

from typing import Annotated

from pydantic import BaseModel, Field, StrictBool, StrictInt, ValidationError

from app.domain.errors import InvalidMapError
from app.domain.map import Map, Tile
from app.map_parsing.errors import MapParseError

PositiveInt = Annotated[StrictInt, Field(gt=0)]


class _TileDocument(BaseModel):
    x: StrictInt
    y: StrictInt
    walkable: StrictBool
    dirty: StrictBool | None = None

    def to_tile(self) -> Tile:
        # An omitted `dirty` means dirty for walkable tiles and clean for walls.
        dirty = self.walkable if self.dirty is None else self.dirty
        return Tile(walkable=self.walkable, dirty=dirty)


class _MapDocument(BaseModel):
    rows: PositiveInt
    cols: PositiveInt
    tiles: list[_TileDocument]


def parse_json_map(content: bytes) -> Map:
    document = _validate_structure(content)
    tiles = _arrange_tiles(document)
    try:
        return Map(tiles)
    except InvalidMapError as error:
        raise MapParseError(str(error)) from error


def _validate_structure(content: bytes) -> _MapDocument:
    try:
        return _MapDocument.model_validate_json(content)
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(map(str, issue['loc'])) or 'document'}: {issue['msg']}"
            for issue in error.errors()
        )
        raise MapParseError(f"Invalid JSON map: {problems}") from None


def _arrange_tiles(document: _MapDocument) -> list[list[Tile]]:
    """Place every tile at its coordinate, requiring each coordinate exactly once."""
    rows, cols = document.rows, document.cols
    # Checked first so absurd declared dimensions never cause a huge allocation.
    if len(document.tiles) != rows * cols:
        raise MapParseError(
            f"Expected {rows * cols} tiles for a {rows}x{cols} map, "
            f"got {len(document.tiles)}; coordinates are missing or duplicated."
        )

    placed: dict[tuple[int, int], Tile] = {}
    for tile in document.tiles:
        if not (0 <= tile.x < cols and 0 <= tile.y < rows):
            raise MapParseError(f"Tile ({tile.x}, {tile.y}) lies outside the {rows}x{cols} map.")
        if (tile.x, tile.y) in placed:
            raise MapParseError(f"Tile ({tile.x}, {tile.y}) appears more than once.")
        placed[(tile.x, tile.y)] = tile.to_tile()

    # The count matches and nothing is duplicated, so every coordinate is present.
    return [[placed[(x, y)] for x in range(cols)] for y in range(rows)]
