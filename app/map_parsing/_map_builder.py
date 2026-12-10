from collections.abc import Sequence

from app.domain.errors import InvalidMapError
from app.domain.map import Map, Tile
from app.map_parsing.errors import MapParseError


def build_map(tiles: Sequence[Sequence[Tile]]) -> Map:
    """Build a Map, reporting a violated map invariant as a parse error of the uploaded file."""
    try:
        return Map(tiles)
    except InvalidMapError as error:
        raise MapParseError(str(error)) from error
