import json

import pytest
from fastapi.testclient import TestClient

from app.domain.geometry import Position
from app.services.cleaning_service import CleaningService

TXT_EXAMPLE = b"oxoo\nooxo\noooo\n"
JSON_EXAMPLE = json.dumps(
    {
        "rows": 2,
        "cols": 3,
        "tiles": [
            {"x": 0, "y": 0, "walkable": True, "dirty": True},
            {"x": 1, "y": 0, "walkable": True, "dirty": False},
            {"x": 2, "y": 0, "walkable": False, "dirty": False},
            {"x": 0, "y": 1, "walkable": True},
            {"x": 1, "y": 1, "walkable": True},
            {"x": 2, "y": 1, "walkable": True},
        ],
    }
).encode()


def upload(client: TestClient, filename: str, content: bytes):
    return client.put("/map", files={"file": (filename, content)})


class TestSuccessfulUpload:
    def test_txt_map_returns_its_summary(self, client: TestClient) -> None:
        response = upload(client, "map.txt", TXT_EXAMPLE)

        assert response.status_code == 200
        assert response.json() == {"rows": 3, "cols": 4, "walkable_tiles": 10}

    def test_json_map_returns_its_summary(self, client: TestClient) -> None:
        response = upload(client, "map.json", JSON_EXAMPLE)

        assert response.status_code == 200
        assert response.json() == {"rows": 2, "cols": 3, "walkable_tiles": 5}

    @pytest.mark.parametrize("filename", ["MAP.TXT", "Map.Txt"])
    def test_extension_is_case_insensitive(self, client: TestClient, filename: str) -> None:
        assert upload(client, filename, TXT_EXAMPLE).status_code == 200

    def test_content_type_header_is_irrelevant(self, client: TestClient) -> None:
        response = client.put(
            "/map", files={"file": ("map.json", JSON_EXAMPLE, "application/octet-stream")}
        )

        assert response.status_code == 200


class TestReplacement:
    def test_new_map_replaces_the_previous_one(
        self, client: TestClient, service: CleaningService
    ) -> None:
        upload(client, "first.txt", TXT_EXAMPLE)

        response = upload(client, "second.txt", b"oo\n")

        assert response.json() == {"rows": 1, "cols": 2, "walkable_tiles": 2}
        assert service.current_map is not None
        assert service.current_map.cols == 2

    def test_new_map_resets_cleanliness(self, client: TestClient, service: CleaningService) -> None:
        upload(client, "map.txt", b"o")
        assert service.current_map is not None
        service.current_map.clean(Position(0, 0))

        upload(client, "map.txt", b"o")

        assert service.current_map.is_dirty(Position(0, 0))

    def test_rejected_upload_keeps_the_previous_map(
        self, client: TestClient, service: CleaningService
    ) -> None:
        upload(client, "map.txt", TXT_EXAMPLE)
        previous = service.current_map

        upload(client, "broken.txt", b"oX")
        upload(client, "map.csv", b"oo")

        assert service.current_map is previous


class TestRejectedUpload:
    @pytest.mark.parametrize("filename", ["map.csv", "map", "map.txt.bak", "map.yaml"])
    def test_unsupported_extension_returns_415(self, client: TestClient, filename: str) -> None:
        response = upload(client, filename, TXT_EXAMPLE)

        assert response.status_code == 415
        assert response.json()["detail"]

    def test_extension_is_checked_before_content(self, client: TestClient) -> None:
        assert upload(client, "map.csv", b"not a map").status_code == 415

    @pytest.mark.parametrize(
        ("filename", "content"),
        [
            ("map.txt", b"oX\n"),
            ("map.txt", b""),
            ("map.json", b"{not json"),
            ("map.json", b'{"rows": 1, "cols": 1, "tiles": []}'),
            ("map.json", TXT_EXAMPLE),
            ("map.txt", JSON_EXAMPLE),
        ],
    )
    def test_invalid_content_returns_422(
        self, client: TestClient, filename: str, content: bytes
    ) -> None:
        response = upload(client, filename, content)

        assert response.status_code == 422
        assert response.json()["detail"]

    def test_missing_file_field_returns_422(self, client: TestClient) -> None:
        response = client.put("/map", files={"upload": ("map.txt", TXT_EXAMPLE)})

        assert response.status_code == 422
