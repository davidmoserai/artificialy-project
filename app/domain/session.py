"""Running one cleaning session: move step by step, clean according to the robot model."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.errors import InvalidStartError
from app.domain.geometry import Direction, Position
from app.domain.map import Map
from app.domain.robots import RobotModel


@dataclass(frozen=True, slots=True)
class Action:
    direction: Direction
    steps: int

    def __post_init__(self) -> None:
        if self.steps < 1:
            raise ValueError(f"An action needs at least one step, got {self.steps}.")


@dataclass(frozen=True, slots=True)
class Collision:
    """The robot tried to enter `position`, which is a wall or lies outside the map."""

    position: Position
    off_map: bool


@dataclass(frozen=True, slots=True)
class SessionResult:
    submitted_actions: int
    successful_steps: int
    cleaned_tiles: tuple[Position, ...]
    final_position: Position
    collision: Collision | None


def run_cleaning_session(
    floor_map: Map,
    start: Position,
    robot_model: RobotModel,
    actions: Sequence[Action],
) -> SessionResult:
    """Process the start tile, then execute the actions one step at a time.

    The map's cleanliness is updated as the robot cleans. A collision stops the
    session before the offending step; cleaning done up to that point is kept.
    """
    if not floor_map.is_walkable(start):
        raise InvalidStartError(f"Start position ({start.x}, {start.y}) is not a walkable tile.")

    robot = _Robot(floor_map, robot_model, start)
    collision = robot.execute(actions)
    return SessionResult(
        submitted_actions=len(actions),
        successful_steps=robot.successful_steps,
        cleaned_tiles=tuple(robot.cleaned_tiles),
        final_position=robot.position,
        collision=collision,
    )


class _Robot:
    """Mutable state of the robot during a single session."""

    def __init__(self, floor_map: Map, model: RobotModel, start: Position) -> None:
        self._map = floor_map
        self._model = model
        self.position = start
        self.successful_steps = 0
        self.cleaned_tiles: list[Position] = []

    def execute(self, actions: Sequence[Action]) -> Collision | None:
        """Run the session; returns the collision that stopped it, if any."""
        self._process_current_tile()
        for action in actions:
            for _ in range(action.steps):
                collision = self._step(action.direction)
                if collision is not None:
                    return collision
        return None

    def _step(self, direction: Direction) -> Collision | None:
        target = self.position.moved(direction)
        if not self._map.is_walkable(target):
            return Collision(target, off_map=not self._map.contains(target))
        self.position = target
        self.successful_steps += 1
        self._process_current_tile()
        return None

    def _process_current_tile(self) -> None:
        if self._model.should_clean(tile_is_dirty=self._map.is_dirty(self.position)):
            self._map.clean(self.position)
            self.cleaned_tiles.append(self.position)
