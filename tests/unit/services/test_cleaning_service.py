from collections.abc import Iterator
from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.domain.errors import InvalidStartError
from app.domain.geometry import Direction, Position
from app.domain.map import Map, Tile
from app.domain.robots import RobotModel
from app.domain.session import Action
from app.services.cleaning_service import CleaningService
from app.services.errors import NoMapLoadedError
from app.services.reports import SessionState
from tests.unit.domain.builders import build_map

DIRTY = Tile(walkable=True, dirty=True)
T0 = datetime(2026, 7, 11, 9, 30, 0, tzinfo=UTC)


class FakeClock:
    """Returns the given instants in order, one per call."""

    def __init__(self, *instants: datetime) -> None:
        self._instants: Iterator[datetime] = iter(instants)

    def __call__(self) -> datetime:
        return next(self._instants)


def sequential_ids() -> Iterator[str]:
    number = 0
    while True:
        number += 1
        yield f"session-{number}"


def make_service(*instants: datetime) -> CleaningService:
    clock = FakeClock(*instants) if instants else FakeClock(*([T0] * 100))
    ids = sequential_ids()
    return CleaningService(clock=clock, id_factory=lambda: next(ids))


class TestMapManagement:
    def test_starts_without_a_map(self) -> None:
        assert CleaningService().current_map is None

    def test_loading_a_map_makes_it_current(self) -> None:
        service = CleaningService()
        floor = Map([[DIRTY]])

        service.load_map(floor)

        assert service.current_map is floor

    def test_loading_another_map_replaces_the_previous_one(self) -> None:
        service = CleaningService()
        service.load_map(Map([[DIRTY]]))
        replacement = Map([[DIRTY, DIRTY]])

        service.load_map(replacement)

        assert service.current_map is replacement


class TestRunningSessions:
    def test_running_without_a_map_fails(self) -> None:
        with pytest.raises(NoMapLoadedError):
            make_service().run_session(Position(0, 0), RobotModel.BASIC, [])

    def test_completed_session_report(self) -> None:
        service = make_service(T0, T0 + timedelta(milliseconds=12))
        service.load_map(build_map("ooo", "ooo"))

        report = service.run_session(
            Position(0, 0),
            RobotModel.BASIC,
            [Action(Direction.EAST, 2), Action(Direction.SOUTH, 1)],
        )

        assert report.id == "session-1"
        assert report.state is SessionState.COMPLETED
        assert report.robot_model is RobotModel.BASIC
        assert report.started_at == T0
        assert report.finished_at == T0 + timedelta(milliseconds=12)
        assert report.duration_ms == 12
        assert report.result.successful_steps == 3
        assert report.result.collision is None

    def test_collision_produces_an_error_report_instead_of_raising(self) -> None:
        service = make_service()
        service.load_map(build_map("ox"))

        report = service.run_session(Position(0, 0), RobotModel.BASIC, [Action(Direction.EAST, 1)])

        assert report.state is SessionState.ERROR
        assert report.result.collision is not None
        assert report.result.collision.position == Position(1, 0)

    def test_sessions_get_unique_ids(self) -> None:
        service = CleaningService()
        service.load_map(build_map("o"))

        first = service.run_session(Position(0, 0), RobotModel.BASIC, [])
        second = service.run_session(Position(0, 0), RobotModel.BASIC, [])

        assert first.id
        assert second.id
        assert first.id != second.id

    def test_cleanliness_persists_between_sessions(self) -> None:
        service = make_service()
        service.load_map(build_map("o"))

        service.run_session(Position(0, 0), RobotModel.PREMIUM, [])
        second = service.run_session(Position(0, 0), RobotModel.PREMIUM, [])

        assert second.result.cleaned_tiles == ()

    def test_loading_a_new_map_resets_cleanliness(self) -> None:
        service = make_service()
        service.load_map(build_map("o"))
        service.run_session(Position(0, 0), RobotModel.PREMIUM, [])

        service.load_map(build_map("o"))
        report = service.run_session(Position(0, 0), RobotModel.PREMIUM, [])

        assert report.result.cleaned_tiles == (Position(0, 0),)


class TestTimestamps:
    def test_timestamps_are_truncated_to_milliseconds(self) -> None:
        service = make_service(T0.replace(microsecond=123_456), T0.replace(microsecond=135_999))
        service.load_map(build_map("o"))

        report = service.run_session(Position(0, 0), RobotModel.BASIC, [])

        assert report.started_at == T0.replace(microsecond=123_000)
        assert report.finished_at == T0.replace(microsecond=135_000)
        assert report.duration_ms == 12

    def test_timestamps_are_normalised_to_utc(self) -> None:
        plus_two = timezone(timedelta(hours=2))
        local = datetime(2026, 7, 11, 11, 30, tzinfo=plus_two)
        service = make_service(local, local)
        service.load_map(build_map("o"))

        report = service.run_session(Position(0, 0), RobotModel.BASIC, [])

        assert report.started_at == T0
        assert report.started_at.utcoffset() == timedelta(0)

    def test_duration_is_never_negative_even_if_the_clock_goes_backwards(self) -> None:
        service = make_service(T0, T0 - timedelta(seconds=1))
        service.load_map(build_map("o"))

        report = service.run_session(Position(0, 0), RobotModel.BASIC, [])

        assert report.duration_ms == 0


class TestHistory:
    def test_history_starts_empty(self) -> None:
        assert make_service().history() == []

    def test_completed_and_error_sessions_are_recorded_oldest_first(self) -> None:
        service = make_service()
        service.load_map(build_map("ox"))

        completed = service.run_session(Position(0, 0), RobotModel.BASIC, [])
        failed = service.run_session(Position(0, 0), RobotModel.BASIC, [Action(Direction.EAST, 1)])

        assert service.history() == [completed, failed]

    def test_order_is_creation_order_even_with_identical_timestamps(self) -> None:
        service = make_service()
        service.load_map(build_map("o"))

        reports = [service.run_session(Position(0, 0), RobotModel.BASIC, []) for _ in range(5)]

        assert service.history() == reports

    def test_invalid_start_is_not_recorded(self) -> None:
        service = make_service()
        service.load_map(build_map("ox"))

        with pytest.raises(InvalidStartError):
            service.run_session(Position(1, 0), RobotModel.BASIC, [])

        assert service.history() == []

    def test_missing_map_is_not_recorded(self) -> None:
        service = make_service()

        with pytest.raises(NoMapLoadedError):
            service.run_session(Position(0, 0), RobotModel.BASIC, [])

        assert service.history() == []

    def test_loading_a_new_map_keeps_history(self) -> None:
        service = make_service()
        service.load_map(build_map("o"))
        report = service.run_session(Position(0, 0), RobotModel.BASIC, [])

        service.load_map(build_map("oo"))

        assert service.history() == [report]

    def test_returned_history_cannot_modify_the_stored_history(self) -> None:
        service = make_service()
        service.load_map(build_map("o"))
        service.run_session(Position(0, 0), RobotModel.BASIC, [])

        service.history().clear()

        assert len(service.history()) == 1
