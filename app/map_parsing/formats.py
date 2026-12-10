"""Choose a map parser from the uploaded filename's extension."""

from collections.abc import Callable

from app.domain.map import Map
from app.map_parsing.errors import UnsupportedMapFormatError
from app.map_parsing.json_parser import parse_json_map
from app.map_parsing.txt_parser import parse_txt_map

MapParser = Callable[[bytes], Map]

_PARSERS_BY_EXTENSION: dict[str, MapParser] = {
    ".txt": parse_txt_map,
    ".json": parse_json_map,
}


def parser_for(filename: str) -> MapParser:
    """The parser for the file's extension, compared case-insensitively."""
    name = filename.lower()
    for extension, parser in _PARSERS_BY_EXTENSION.items():
        if name.endswith(extension):
            return parser
    supported = ", ".join(_PARSERS_BY_EXTENSION)
    raise UnsupportedMapFormatError(
        f"Unsupported map file {filename!r}; the extension must be one of: {supported}."
    )
