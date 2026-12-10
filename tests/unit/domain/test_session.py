import pytest

from app.domain.errors import InvalidStartError
from app.domain.geometry import Direction, Position
from app.domain.robots import RobotModel
from app.domain.session import Action, run_cleaning_session
from tests.unit.domain.builders import build_map

BASIC = RobotModel.BASIC
PREMIUM = RobotModel.PREMIUM
NORTH, EAST, SOUTH, WEST = Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST


def P(x: int, y: int) -> Position:
    return Position(x, y)


class TestCompletedSession:
    def test_assignment_example(self) -> None:
        floor = build_map("oooo", "oooo")

        result = run_cleaning_session(floor, P(0, 0), BASIC, [Action(EAST, 2), Action(SOUTH, 1)])

        assert result.collision is None
        assert result.submitted_actions == 2
        assert result.successful_steps == 3
        assert result.cleaned_tiles == (P(0, 0), P(1, 0), P(2, 0), P(2, 1))
        assert result.final_position == P(2, 1)

    def test_without_actions_only_the_start_tile_is_processed(self) -> None:
        result = run_cleaning_session(build_map("oo"), P(1, 0), BASIC, [])

        assert result.collision is None
        assert result.submitted_actions == 0
        assert result.successful_steps == 0
        assert result.cleaned_tiles == (P(1, 0),)
        assert result.final_position == P(1, 0)

    @pytest.mark.parametrize(
        ("direction", "expected_end"),
        [(NORTH, P(1, 0)), (EAST, P(2, 1)), (SOUTH, P(1, 2)), (WEST, P(0, 1))],
    )
    def test_moves_in_every_direction(self, direction: Direction, expected_end: Position) -> None:
        floor = build_map("ooo", "ooo", "ooo")

        result = run_cleaning_session(floor, P(1, 1), BASIC, [Action(direction, 1)])

        assert result.final_position == expected_end

    def test_each_step_of_a_multi_step_action_is_processed(self) -> None:
        result = run_cleaning_session(build_map("oooo"), P(0, 0), BASIC, [Action(EAST, 3)])

        assert result.cleaned_tiles == (P(0, 0), P(1, 0), P(2, 0), P(3, 0))
        assert result.successful_steps == 3


class TestRobotModels:
    def test_basic_robot_reports_every_visit_including_revisits(self) -> None:
        result = run_cleaning_session(
            build_map("oo"), P(0, 0), BASIC, [Action(EAST, 1), Action(WEST, 1)]
        )

        assert result.cleaned_tiles == (P(0, 0), P(1, 0), P(0, 0))

    def test_basic_robot_cleans_tiles_that_are_already_clean(self) -> None:
        result = run_cleaning_session(build_map(".."), P(0, 0), BASIC, [Action(EAST, 1)])

        assert result.cleaned_tiles == (P(0, 0), P(1, 0))

    def test_premium_robot_cleans_a_revisited_tile_only_once(self) -> None:
        result = run_cleaning_session(
            build_map("oo"), P(0, 0), PREMIUM, [Action(EAST, 1), Action(WEST, 1)]
        )

        assert result.cleaned_tiles == (P(0, 0), P(1, 0))

    def test_premium_robot_skips_tiles_that_are_already_clean(self) -> None:
        result = run_cleaning_session(build_map(".o."), P(0, 0), PREMIUM, [Action(EAST, 2)])

        assert result.cleaned_tiles == (P(1, 0),)
        assert result.successful_steps == 2

    @pytest.mark.parametrize("model", [BASIC, PREMIUM])
    def test_cleaned_tiles_are_marked_clean_on_the_map(self, model: RobotModel) -> None:
        floor = build_map("ooo")

        run_cleaning_session(floor, P(0, 0), model, [Action(EAST, 1)])

        assert not floor.is_dirty(P(0, 0))
        assert not floor.is_dirty(P(1, 0))
        assert floor.is_dirty(P(2, 0))

    def test_premium_assignment_example_cleanliness_persists_across_sessions(self) -> None:
        floor = build_map("o.")

        first = run_cleaning_session(floor, P(0, 0), PREMIUM, [Action(EAST, 1)])
        second = run_cleaning_session(floor, P(0, 0), PREMIUM, [Action(EAST, 1)])

        assert first.cleaned_tiles == (P(0, 0),)
        assert second.cleaned_tiles == ()


class TestCollision:
    def test_stops_before_a_non_walkable_tile(self) -> None:
        floor = build_map("ooxo")

        result = run_cleaning_session(floor, P(0, 0), BASIC, [Action(EAST, 3)])

        assert result.collision is not None
        assert result.collision.position == P(2, 0)
        assert not result.collision.off_map
        assert result.final_position == P(1, 0)
        assert result.successful_steps == 1
        assert result.cleaned_tiles == (P(0, 0), P(1, 0))

    def test_later_steps_and_actions_are_not_executed(self) -> None:
        floor = build_map("oox", "ooo")

        result = run_cleaning_session(
            floor, P(0, 0), BASIC, [Action(EAST, 5), Action(SOUTH, 1), Action(WEST, 1)]
        )

        assert result.submitted_actions == 3
        assert result.successful_steps == 1
        assert result.final_position == P(1, 0)
        assert floor.is_dirty(P(1, 1))

    def test_cleaning_before_the_collision_is_kept_on_the_map(self) -> None:
        floor = build_map("oox")

        run_cleaning_session(floor, P(0, 0), PREMIUM, [Action(EAST, 2)])

        assert not floor.is_dirty(P(0, 0))
        assert not floor.is_dirty(P(1, 0))

    @pytest.mark.parametrize(
        ("direction", "attempted"),
        [(NORTH, P(0, -1)), (WEST, P(-1, 0)), (EAST, P(2, 0)), (SOUTH, P(0, 1))],
    )
    def test_leaving_the_map_reports_the_outside_coordinate(
        self, direction: Direction, attempted: Position
    ) -> None:
        start = P(1, 0) if direction is EAST else P(0, 0)

        result = run_cleaning_session(build_map("oo"), start, BASIC, [Action(direction, 1)])

        assert result.collision is not None
        assert result.collision.position == attempted
        assert result.collision.off_map
        assert result.final_position == start

    def test_collision_on_the_first_step_still_processes_the_start_tile(self) -> None:
        result = run_cleaning_session(build_map("ox"), P(0, 0), BASIC, [Action(EAST, 1)])

        assert result.successful_steps == 0
        assert result.cleaned_tiles == (P(0, 0),)
        assert result.final_position == P(0, 0)

    def test_huge_step_counts_stop_at_the_boundary(self) -> None:
        result = run_cleaning_session(build_map("ooo"), P(0, 0), BASIC, [Action(EAST, 10**12)])

        assert result.successful_steps == 2
        assert result.collision is not None
        assert result.collision.position == P(3, 0)


class TestInvalidInput:
    @pytest.mark.parametrize("start", [P(1, 0), P(-1, 0), P(0, -1), P(2, 0), P(0, 5)])
    def test_start_must_be_a_walkable_tile_on_the_map(self, start: Position) -> None:
        floor = build_map("ox")

        with pytest.raises(InvalidStartError):
            run_cleaning_session(floor, start, BASIC, [])

    def test_invalid_start_leaves_the_map_untouched(self) -> None:
        floor = build_map("ox")

        with pytest.raises(InvalidStartError):
            run_cleaning_session(floor, P(1, 0), BASIC, [])

        assert floor.is_dirty(P(0, 0))

    @pytest.mark.parametrize("steps", [0, -1])
    def test_actions_need_at_least_one_step(self, steps: int) -> None:
        with pytest.raises(ValueError):
            Action(EAST, steps)
