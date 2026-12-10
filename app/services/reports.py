"""The record of one cleaning session, as reported to clients and kept in history."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from app.domain.robots import RobotModel
from app.domain.session import SessionResult


class SessionState(StrEnum):
    COMPLETED = "completed"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class SessionReport:
    id: str
    started_at: datetime
    finished_at: datetime
    robot_model: RobotModel
    result: SessionResult

    @property
    def state(self) -> SessionState:
        return SessionState.COMPLETED if self.result.collision is None else SessionState.ERROR

    @property
    def duration_ms(self) -> int:
        # Clamped because a wall clock can be adjusted backwards between the two readings.
        return max(0, (self.finished_at - self.started_at) // timedelta(milliseconds=1))
