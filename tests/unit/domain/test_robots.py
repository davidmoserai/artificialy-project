import pytest

from app.domain.robots import RobotModel


def test_basic_robot_cleans_dirty_tiles() -> None:
    assert RobotModel.BASIC.should_clean(tile_is_dirty=True)


def test_basic_robot_cleans_already_clean_tiles() -> None:
    assert RobotModel.BASIC.should_clean(tile_is_dirty=False)


def test_premium_robot_cleans_dirty_tiles() -> None:
    assert RobotModel.PREMIUM.should_clean(tile_is_dirty=True)


def test_premium_robot_skips_clean_tiles() -> None:
    assert not RobotModel.PREMIUM.should_clean(tile_is_dirty=False)


@pytest.mark.parametrize("value", ["basic", "premium"])
def test_models_are_identified_by_their_lowercase_name(value: str) -> None:
    assert RobotModel(value).value == value
