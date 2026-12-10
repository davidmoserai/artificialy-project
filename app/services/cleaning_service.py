"""Application service: owns the current map and the session history for the process lifetime."""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from uuid import uuid4

from app.domain.geometry import Position
from app.domain.map import Map
from app.domain.robots import RobotModel
from app.domain.session import Action, run_cleaning_session
from app.services.errors import NoMapLoadedError
from app.services.history import SessionHistory
from app.services.reports import SessionReport

Clock = Callable[[], datetime]
IdFactory = Callable[[], str]


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


class CleaningService:
    def __init__(self, clock: Clock = utc_now, id_factory: IdFactory = new_uuid) -> None:
        self._clock = clock
        self._new_id = id_factory
        self._map: Map | None = None
        self._history = SessionHistory()

    @property
    def current_map(self) -> Map | None:
        return self._map

    def load_map(self, new_map: Map) -> None:
        """Replace the current map; its tiles carry their own initial cleanliness."""
        self._map = new_map

    def run_session(
        self, start: Position, robot_model: RobotModel, actions: Sequence[Action]
    ) -> SessionReport:
        """Run and record a session. A collision yields an error report, not an exception.

        Raises NoMapLoadedError or InvalidStartError without recording anything.
        """
        if self._map is None:
            raise NoMapLoadedError("No map has been loaded yet; upload one via PUT /map.")

        started_at = self._now()
        result = run_cleaning_session(self._map, start, robot_model, actions)
        finished_at = self._now()

        report = SessionReport(
            id=self._new_id(),
            started_at=started_at,
            finished_at=finished_at,
            robot_model=robot_model,
            result=result,
        )
        self._history.add(report)
        return report

    def history(self) -> list[SessionReport]:
        """All recorded sessions, oldest first."""
        return self._history.all()

    def _now(self) -> datetime:
        """The current UTC time at the millisecond precision used in reports."""
        now = self._clock().astimezone(UTC)
        return now.replace(microsecond=now.microsecond // 1000 * 1000)
