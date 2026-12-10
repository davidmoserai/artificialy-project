import pytest

from app.domain.geometry import Direction, Position


@pytest.mark.parametrize(
    ("direction", "expected"),
    [
        (Direction.NORTH, Position(2, 1)),
        (Direction.EAST, Position(3, 2)),
        (Direction.SOUTH, Position(2, 3)),
        (Direction.WEST, Position(1, 2)),
    ],
)
def test_moving_one_step_applies_the_direction_delta(
    direction: Direction, expected: Position
) -> None:
    assert Position(2, 2).moved(direction) == expected


def test_moving_does_not_change_the_original_position() -> None:
    origin = Position(0, 0)

    origin.moved(Direction.EAST)

    assert origin == Position(0, 0)


def test_moving_past_the_origin_yields_negative_coordinates() -> None:
    assert Position(0, 0).moved(Direction.NORTH) == Position(0, -1)
    assert Position(0, 0).moved(Direction.WEST) == Position(-1, 0)


def test_positions_with_equal_coordinates_are_interchangeable() -> None:
    assert Position(1, 2) == Position(1, 2)
    assert len({Position(1, 2), Position(1, 2)}) == 1


@pytest.mark.parametrize("value", ["north", "east", "south", "west"])
def test_directions_are_identified_by_their_lowercase_name(value: str) -> None:
    assert Direction(value).value == value
