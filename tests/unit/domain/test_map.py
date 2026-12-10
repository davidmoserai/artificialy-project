import pytest

from app.domain.errors import InvalidMapError
from app.domain.geometry import Position
from app.domain.map import Map, Tile

# Shorthands keep grids in tests readable: they mirror the TXT format.
D = Tile(walkable=True, dirty=True)
C = Tile(walkable=True, dirty=False)
X = Tile(walkable=False, dirty=False)


@pytest.fixture
def spec_example_map() -> Map:
    """The 3x4 example from the assignment: oxoo / ooxo / oooo."""
    return Map(
        [
            [D, X, D, D],
            [D, D, X, D],
            [D, D, D, D],
        ]
    )


class TestDimensions:
    def test_reports_rows_cols_and_walkable_tile_count(self, spec_example_map: Map) -> None:
        assert spec_example_map.rows == 3
        assert spec_example_map.cols == 4
        assert spec_example_map.walkable_tile_count == 10

    def test_single_tile_map_is_valid(self) -> None:
        single = Map([[D]])

        assert (single.rows, single.cols, single.walkable_tile_count) == (1, 1, 1)

    def test_map_without_walkable_tiles_is_valid(self) -> None:
        assert Map([[X, X]]).walkable_tile_count == 0


class TestWalkability:
    def test_walkable_and_non_walkable_tiles(self, spec_example_map: Map) -> None:
        assert spec_example_map.is_walkable(Position(0, 0))
        assert not spec_example_map.is_walkable(Position(1, 0))
        assert not spec_example_map.is_walkable(Position(2, 1))

    @pytest.mark.parametrize(
        "outside",
        [Position(-1, 0), Position(0, -1), Position(4, 0), Position(0, 3), Position(99, 99)],
    )
    def test_positions_outside_the_map_are_not_walkable(
        self, spec_example_map: Map, outside: Position
    ) -> None:
        assert not spec_example_map.contains(outside)
        assert not spec_example_map.is_walkable(outside)

    def test_corners_are_inside_the_map(self, spec_example_map: Map) -> None:
        assert spec_example_map.contains(Position(0, 0))
        assert spec_example_map.contains(Position(3, 2))


class TestCleanliness:
    def test_initial_dirt_state_comes_from_the_tiles(self) -> None:
        grid = Map([[D, C, X]])

        assert grid.is_dirty(Position(0, 0))
        assert not grid.is_dirty(Position(1, 0))
        assert not grid.is_dirty(Position(2, 0))

    def test_cleaning_a_dirty_tile_makes_it_clean(self) -> None:
        grid = Map([[D]])

        grid.clean(Position(0, 0))

        assert not grid.is_dirty(Position(0, 0))

    def test_cleaning_a_clean_tile_keeps_it_clean(self) -> None:
        grid = Map([[C]])

        grid.clean(Position(0, 0))

        assert not grid.is_dirty(Position(0, 0))

    def test_cleaning_one_tile_leaves_others_untouched(self) -> None:
        grid = Map([[D, D]])

        grid.clean(Position(0, 0))

        assert grid.is_dirty(Position(1, 0))

    @pytest.mark.parametrize("target", [Position(1, 0), Position(5, 5)])
    def test_only_walkable_tiles_can_be_cleaned(self, target: Position) -> None:
        grid = Map([[D, X]])

        with pytest.raises(ValueError):
            grid.clean(target)


class TestInvariants:
    def test_rejects_a_map_without_rows(self) -> None:
        with pytest.raises(InvalidMapError):
            Map([])

    def test_rejects_a_map_without_columns(self) -> None:
        with pytest.raises(InvalidMapError):
            Map([[]])

    def test_rejects_rows_of_different_lengths(self) -> None:
        with pytest.raises(InvalidMapError):
            Map([[D, D], [D]])

    def test_rejects_a_dirty_non_walkable_tile(self) -> None:
        with pytest.raises(InvalidMapError):
            Map([[Tile(walkable=False, dirty=True)]])
