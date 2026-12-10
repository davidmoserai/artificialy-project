"""Robot models and the cleaning policy that distinguishes them."""

from collections.abc import Callable
from enum import StrEnum


class RobotModel(StrEnum):
    BASIC = "basic"
    PREMIUM = "premium"

    def should_clean(self, *, tile_is_dirty: bool) -> bool:
        """Whether this model performs a cleaning operation on a visited tile."""
        return _CLEANING_POLICIES[self](tile_is_dirty)


def _clean_every_tile(tile_is_dirty: bool) -> bool:
    return True


def _clean_only_dirty_tiles(tile_is_dirty: bool) -> bool:
    return tile_is_dirty


_CLEANING_POLICIES: dict[RobotModel, Callable[[bool], bool]] = {
    RobotModel.BASIC: _clean_every_tile,
    RobotModel.PREMIUM: _clean_only_dirty_tiles,
}
