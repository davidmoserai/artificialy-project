"""Request and response bodies of the HTTP API, and their mapping to domain types."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from app.api.formatting import Timestamp
from app.domain.geometry import Direction, Position
from app.domain.map import Map
from app.domain.robots import RobotModel
from app.domain.session import Action, Collision
from app.services.reports import SessionReport, SessionState


class HealthStatus(BaseModel):
    status: Literal["ok"] = "ok"


class ErrorResponse(BaseModel):
    detail: str


class MapSummary(BaseModel):
    rows: int
    cols: int
    walkable_tiles: int

    @classmethod
    def of(cls, floor_map: Map) -> "MapSummary":
        return cls(
            rows=floor_map.rows,
            cols=floor_map.cols,
            walkable_tiles=floor_map.walkable_tile_count,
        )


class Coordinate(BaseModel):
    x: StrictInt
    y: StrictInt

    @classmethod
    def of(cls, position: Position) -> "Coordinate":
        return cls(x=position.x, y=position.y)

    def to_position(self) -> Position:
        return Position(self.x, self.y)


class ActionRequest(BaseModel):
    direction: Direction
    steps: Annotated[StrictInt, Field(ge=1)]

    def to_action(self) -> Action:
        return Action(self.direction, self.steps)


class CleanRequest(BaseModel):
    start: Coordinate
    robot_model: RobotModel
    actions: list[ActionRequest]

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "start": {"x": 0, "y": 0},
                    "robot_model": "basic",
                    "actions": [
                        {"direction": "east", "steps": 2},
                        {"direction": "south", "steps": 1},
                    ],
                }
            ]
        }
    )


class CollisionError(BaseModel):
    code: Literal["collision"] = "collision"
    message: str
    position: Coordinate

    @classmethod
    def of(cls, collision: Collision) -> "CollisionError":
        message = (
            "The robot cannot move outside the map."
            if collision.off_map
            else "The robot cannot enter a non-walkable tile."
        )
        return cls(message=message, position=Coordinate.of(collision.position))


class SessionReportResponse(BaseModel):
    id: str
    started_at: Timestamp
    finished_at: Timestamp
    state: SessionState
    robot_model: RobotModel
    submitted_actions: int
    successful_steps: int
    cleaned_tiles: list[Coordinate]
    final_position: Coordinate
    duration_ms: int
    error: CollisionError | None

    @classmethod
    def of(cls, report: SessionReport) -> "SessionReportResponse":
        result = report.result
        return cls(
            id=report.id,
            started_at=report.started_at,
            finished_at=report.finished_at,
            state=report.state,
            robot_model=report.robot_model,
            submitted_actions=result.submitted_actions,
            successful_steps=result.successful_steps,
            cleaned_tiles=[Coordinate.of(tile) for tile in result.cleaned_tiles],
            final_position=Coordinate.of(result.final_position),
            duration_ms=report.duration_ms,
            error=CollisionError.of(result.collision) if result.collision else None,
        )
