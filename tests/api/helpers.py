"""Request helpers shared by API tests."""

from datetime import UTC, datetime
from typing import Any

import httpx2
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_cleaning_service
from app.services.cleaning_service import CleaningService

T0 = datetime(2026, 7, 11, 9, 30, 0, tzinfo=UTC)


def use_service(app: FastAPI, service: CleaningService) -> None:
    """Serve requests with `service`, e.g. one built with a fake clock."""
    app.dependency_overrides[get_cleaning_service] = lambda: service


def upload_map(client: TestClient, filename: str, content: str | bytes) -> httpx2.Response:
    data = content.encode() if isinstance(content, str) else content
    return client.put("/map", files={"file": (filename, data)})


def load_map(client: TestClient, filename: str, content: str | bytes) -> None:
    """Upload a map that the test relies on being valid."""
    response = upload_map(client, filename, content)
    assert response.status_code == 200, response.text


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


def history_ids(client: TestClient) -> list[str]:
    """Session ids from GET /history, oldest first."""
    lines = client.get("/history").text.splitlines()
    return [line.split(",")[0] for line in lines[1:]]
