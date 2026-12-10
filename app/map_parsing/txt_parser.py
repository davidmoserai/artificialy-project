"""Parse the TXT map format: one line per row, ``o`` = walkable and dirty, ``x`` = wall."""

import re

from app.domain.errors import InvalidMapError
from app.domain.map import Map, Tile
from app.map_parsing.errors import MapParseError

_TILES = {
    "o": Tile(walkable=True, dirty=True),
    "x": Tile(walkable=False),
}
_LINE_ENDING = re.compile(r"\r?\n")


def parse_txt_map(content: bytes) -> Map:
    lines = _split_rows(_decode(content))
    tiles = [_parse_row(line, line_number) for line_number, line in enumerate(lines, start=1)]
    try:
        return Map(tiles)
    except InvalidMapError as error:
        raise MapParseError(str(error)) from error


def _decode(content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as error:
        raise MapParseError("A TXT map must be UTF-8 encoded text.") from error


def _split_rows(text: str) -> list[str]:
    """Split on Unix or Windows line endings, allowing exactly one after the last row."""
    if text.endswith("\r\n"):
        text = text[:-2]
    elif text.endswith("\n"):
        text = text[:-1]
    if not text:
        raise MapParseError("A TXT map must contain at least one row.")
    return _LINE_ENDING.split(text)


def _parse_row(line: str, line_number: int) -> list[Tile]:
    if not line:
        raise MapParseError(f"Blank line {line_number} is not allowed inside the grid.")
    try:
        return [_TILES[char] for char in line]
    except KeyError as error:
        raise MapParseError(
            f"Invalid tile character {error.args[0]!r} on line {line_number}; "
            "only 'o' and 'x' are allowed."
        ) from None
