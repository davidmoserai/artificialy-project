import pytest

from app.domain.geometry import Position
from app.map_parsing.errors import MapParseError
from app.map_parsing.txt_parser import parse_txt_map


class TestValidMaps:
    def test_parses_the_assignment_example(self) -> None:
        grid = parse_txt_map(b"oxoo\nooxo\noooo\n")

        assert (grid.rows, grid.cols, grid.walkable_tile_count) == (3, 4, 10)

    def test_o_is_walkable_and_dirty_and_x_is_non_walkable(self) -> None:
        grid = parse_txt_map(b"ox")

        assert grid.is_walkable(Position(0, 0))
        assert grid.is_dirty(Position(0, 0))
        assert not grid.is_walkable(Position(1, 0))

    def test_rows_map_to_y_and_columns_to_x(self) -> None:
        grid = parse_txt_map(b"ox\nxx")

        assert grid.is_walkable(Position(0, 0))
        assert not grid.is_walkable(Position(1, 0))
        assert not grid.is_walkable(Position(0, 1))

    @pytest.mark.parametrize(
        "content",
        [
            b"oo\nox",
            b"oo\nox\n",
            b"oo\r\nox",
            b"oo\r\nox\r\n",
        ],
        ids=["unix", "unix-trailing", "windows", "windows-trailing"],
    )
    def test_accepts_unix_and_windows_line_endings_with_optional_trailing_one(
        self, content: bytes
    ) -> None:
        grid = parse_txt_map(content)

        assert (grid.rows, grid.cols, grid.walkable_tile_count) == (2, 2, 3)

    def test_parses_a_single_tile_map(self) -> None:
        grid = parse_txt_map(b"o")

        assert (grid.rows, grid.cols, grid.walkable_tile_count) == (1, 1, 1)


class TestInvalidMaps:
    @pytest.mark.parametrize(
        "content",
        [
            pytest.param(b"", id="empty-file"),
            pytest.param(b"\n", id="only-a-line-ending"),
            pytest.param(b"\r\n", id="only-a-windows-line-ending"),
            pytest.param(b"oo\n\n", id="two-trailing-line-endings"),
            pytest.param(b"oo\r\n\r\n", id="two-trailing-windows-line-endings"),
            pytest.param(b"oo\n\noo", id="blank-line-inside-grid"),
            pytest.param(b"\noo", id="leading-blank-line"),
            pytest.param(b"oo\no", id="ragged-rows"),
            pytest.param(b"oO", id="uppercase-o"),
            pytest.param(b"oX", id="uppercase-x"),
            pytest.param(b"o o", id="space"),
            pytest.param(b"oo \n", id="trailing-space"),
            pytest.param(b"o\to", id="tab"),
            pytest.param(b"o1", id="other-character"),
            pytest.param(b"oo\roo", id="lone-carriage-return-separator"),
            pytest.param(b"oo\r", id="lone-carriage-return-at-end"),
            pytest.param(b"\xff\xfe", id="not-utf8"),
        ],
    )
    def test_rejects_invalid_content(self, content: bytes) -> None:
        with pytest.raises(MapParseError):
            parse_txt_map(content)

    def test_error_message_explains_the_problem(self) -> None:
        with pytest.raises(MapParseError, match="line 2"):
            parse_txt_map(b"oo\noX")
