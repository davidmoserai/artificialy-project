import json
from typing import Any

import pytest

from app.domain.geometry import Position
from app.map_parsing.errors import MapParseError
from app.map_parsing.json_parser import parse_json_map


def encode(document: Any) -> bytes:
    return json.dumps(document).encode()


def full_grid(rows: int, cols: int, **tile_fields: Any) -> list[dict[str, Any]]:
    """Every coordinate of a rows x cols rectangle as walkable tiles."""
    return [
        {"x": x, "y": y, "walkable": True, **tile_fields} for y in range(rows) for x in range(cols)
    ]


ASSIGNMENT_EXAMPLE = {
    "rows": 2,
    "cols": 3,
    "tiles": [
        {"x": 0, "y": 0, "walkable": True, "dirty": True},
        {"x": 1, "y": 0, "walkable": True, "dirty": False},
        {"x": 2, "y": 0, "walkable": False, "dirty": False},
        {"x": 0, "y": 1, "walkable": True},
        {"x": 1, "y": 1, "walkable": True},
        {"x": 2, "y": 1, "walkable": True},
    ],
}


class TestValidMaps:
    def test_parses_the_assignment_example(self) -> None:
        grid = parse_json_map(encode(ASSIGNMENT_EXAMPLE))

        assert (grid.rows, grid.cols, grid.walkable_tile_count) == (2, 3, 5)
        assert grid.is_dirty(Position(0, 0))
        assert not grid.is_dirty(Position(1, 0))
        assert not grid.is_walkable(Position(2, 0))

    def test_walkable_tile_without_dirty_field_starts_dirty(self) -> None:
        grid = parse_json_map(encode(ASSIGNMENT_EXAMPLE))

        assert grid.is_dirty(Position(0, 1))

    def test_non_walkable_tile_may_omit_dirty(self) -> None:
        document = {"rows": 1, "cols": 1, "tiles": [{"x": 0, "y": 0, "walkable": False}]}

        grid = parse_json_map(encode(document))

        assert not grid.is_walkable(Position(0, 0))
        assert not grid.is_dirty(Position(0, 0))

    def test_tiles_may_appear_in_any_order(self) -> None:
        document = {
            "rows": 1,
            "cols": 2,
            "tiles": [
                {"x": 1, "y": 0, "walkable": False},
                {"x": 0, "y": 0, "walkable": True},
            ],
        }

        grid = parse_json_map(encode(document))

        assert grid.is_walkable(Position(0, 0))
        assert not grid.is_walkable(Position(1, 0))

    def test_unknown_fields_are_ignored(self) -> None:
        document = {"rows": 1, "cols": 1, "name": "kitchen", "tiles": full_grid(1, 1, color="red")}

        assert parse_json_map(encode(document)).walkable_tile_count == 1


def with_changes(**changes: Any) -> bytes:
    """The assignment example with top-level fields replaced or removed (value None)."""
    document = {**ASSIGNMENT_EXAMPLE, **changes}
    return encode({key: value for key, value in document.items() if value is not None})


def with_tile(index: int, **changes: Any) -> bytes:
    """The assignment example with one tile's fields replaced or removed (value None)."""
    tiles = [dict(tile) for tile in ASSIGNMENT_EXAMPLE["tiles"]]
    merged = {**tiles[index], **changes}
    tiles[index] = {key: value for key, value in merged.items() if value is not None}
    return encode({**ASSIGNMENT_EXAMPLE, "tiles": tiles})


class TestInvalidMaps:
    @pytest.mark.parametrize(
        "content",
        [
            pytest.param(b"", id="empty-file"),
            pytest.param(b"{not json", id="malformed-json"),
            pytest.param(b"\xff\xfe", id="not-utf8"),
            pytest.param(b"[]", id="top-level-array"),
            pytest.param(b'"map"', id="top-level-string"),
            pytest.param(b"null", id="top-level-null"),
        ],
    )
    def test_rejects_content_that_is_not_a_json_object(self, content: bytes) -> None:
        with pytest.raises(MapParseError):
            parse_json_map(content)

    @pytest.mark.parametrize(
        "content",
        [
            pytest.param(with_changes(rows=None), id="missing-rows"),
            pytest.param(with_changes(cols=None), id="missing-cols"),
            pytest.param(with_changes(tiles=None), id="missing-tiles"),
            pytest.param(with_changes(rows=0), id="zero-rows"),
            pytest.param(with_changes(cols=-3), id="negative-cols"),
            pytest.param(with_changes(rows=2.0), id="float-rows"),
            pytest.param(with_changes(rows="2"), id="string-rows"),
            pytest.param(with_changes(cols=True), id="boolean-cols"),
            pytest.param(with_changes(tiles={}), id="tiles-not-a-list"),
        ],
    )
    def test_rejects_invalid_dimensions_or_tile_list(self, content: bytes) -> None:
        with pytest.raises(MapParseError):
            parse_json_map(content)

    @pytest.mark.parametrize(
        "content",
        [
            pytest.param(with_tile(0, x=None), id="missing-x"),
            pytest.param(with_tile(0, y=None), id="missing-y"),
            pytest.param(with_tile(0, x=0.0), id="float-x"),
            pytest.param(with_tile(0, y="0"), id="string-y"),
            pytest.param(with_tile(0, x=False), id="boolean-x"),
            pytest.param(with_tile(0, x=-1), id="negative-x"),
            pytest.param(with_tile(0, x=3), id="x-equal-to-cols"),
            pytest.param(with_tile(0, y=2), id="y-equal-to-rows"),
            pytest.param(with_tile(0, walkable=None), id="missing-walkable"),
            pytest.param(with_tile(0, walkable=1), id="non-boolean-walkable"),
            pytest.param(with_tile(2, dirty=True), id="dirty-non-walkable"),
        ],
    )
    def test_rejects_invalid_tiles(self, content: bytes) -> None:
        with pytest.raises(MapParseError):
            parse_json_map(content)

    def test_rejects_a_missing_coordinate(self) -> None:
        document = {"rows": 1, "cols": 2, "tiles": full_grid(1, 1)}

        with pytest.raises(MapParseError, match="missing"):
            parse_json_map(encode(document))

    def test_rejects_a_duplicate_coordinate(self) -> None:
        tiles = [{"x": 0, "y": 0, "walkable": True}, {"x": 0, "y": 0, "walkable": False}]
        document = {"rows": 1, "cols": 2, "tiles": tiles}

        with pytest.raises(MapParseError, match="more than once"):
            parse_json_map(encode(document))

    def test_rejects_a_duplicate_that_hides_a_missing_coordinate(self) -> None:
        tiles = full_grid(1, 2)
        tiles[1] = {"x": 0, "y": 0, "walkable": True}
        document = {"rows": 1, "cols": 2, "tiles": tiles}

        with pytest.raises(MapParseError):
            parse_json_map(encode(document))

    def test_rejects_an_empty_tile_list(self) -> None:
        with pytest.raises(MapParseError):
            parse_json_map(with_changes(tiles=[]))

    def test_huge_declared_dimensions_fail_fast_instead_of_allocating(self) -> None:
        document = {"rows": 10**9, "cols": 10**9, "tiles": full_grid(1, 1)}

        with pytest.raises(MapParseError):
            parse_json_map(encode(document))
