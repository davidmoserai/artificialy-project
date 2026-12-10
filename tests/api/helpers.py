"""Request helpers shared by API tests."""

from datetime import UTC, datetime
from typing import Any

import httpx2
from fastapi.testclient import TestClient

T0 = datetime(2026, 7, 11, 9, 30, 0, tzinfo=UTC)


def load_txt_map(client: TestClient, content: str) -> None:
    response = client.put("/map", files={"file": ("map.txt", content.encode())})
    assert response.status_code == 200


def load_json_map(client: TestClient, document: str) -> None:
    response = client.put("/map", files={"file": ("map.json", document.encode())})
    assert response.status_code == 200


def clean(
    client: TestClient,
    start: Any = None,
    robot_model: Any = "basic",
    actions: Any = None,
) -> httpx2.Response:
    body = {
        "start": start if start is not None else {"x": 0, "y": 0},
        "robot_model": robot_model,
        "actions": actions if actions is not None else [],
    }
    return client.post("/clean", json=body)
