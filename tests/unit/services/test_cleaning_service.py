from app.domain.map import Map, Tile
from app.services.cleaning_service import CleaningService

DIRTY = Tile(walkable=True, dirty=True)


def test_starts_without_a_map() -> None:
    assert CleaningService().current_map is None


def test_loading_a_map_makes_it_current() -> None:
    service = CleaningService()
    floor = Map([[DIRTY]])

    service.load_map(floor)

    assert service.current_map is floor


def test_loading_another_map_replaces_the_previous_one() -> None:
    service = CleaningService()
    service.load_map(Map([[DIRTY]]))
    replacement = Map([[DIRTY, DIRTY]])

    service.load_map(replacement)

    assert service.current_map is replacement
