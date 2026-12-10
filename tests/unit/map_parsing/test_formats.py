import pytest

from app.map_parsing.errors import UnsupportedMapFormatError
from app.map_parsing.formats import parser_for
from app.map_parsing.json_parser import parse_json_map
from app.map_parsing.txt_parser import parse_txt_map


@pytest.mark.parametrize("filename", ["map.txt", "MAP.TXT", "floor.Txt", "dir/map.txt"])
def test_txt_extension_selects_the_txt_parser(filename: str) -> None:
    assert parser_for(filename) is parse_txt_map


@pytest.mark.parametrize("filename", ["map.json", "MAP.JSON", "floor.Json"])
def test_json_extension_selects_the_json_parser(filename: str) -> None:
    assert parser_for(filename) is parse_json_map


@pytest.mark.parametrize(
    "filename", ["map.csv", "map", "map.txt.bak", "map.jsonl", "maptxt", "map.txt ", ""]
)
def test_other_extensions_are_unsupported(filename: str) -> None:
    with pytest.raises(UnsupportedMapFormatError):
        parser_for(filename)
