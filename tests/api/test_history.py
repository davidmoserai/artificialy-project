import csv
import io

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.services.cleaning_service import CleaningService
from tests.api.helpers import T0, clean, load_map, use_service
from tests.fakes import FakeClock

HEADER = [
    "id",
    "started_at",
    "state",
    "robot_model",
    "submitted_actions",
    "successful_steps",
    "cleaned_tiles",
    "duration_ms",
]


def history_rows(client: TestClient) -> list[list[str]]:
    response = client.get("/history")
    assert response.status_code == 200
    return list(csv.reader(io.StringIO(response.text)))


def test_returns_csv_media_type(client: TestClient) -> None:
    response = client.get("/history")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")


def test_empty_history_returns_only_the_header(client: TestClient) -> None:
    assert history_rows(client) == [HEADER]


def test_rows_match_the_json_reports(client: TestClient) -> None:
    load_map(client, "map.txt", "oox")
    completed = clean(client, actions=[{"direction": "east", "steps": 1}]).json()
    failed = clean(client, robot_model="premium", actions=[{"direction": "east", "steps": 9}])
    failed = failed.json()

    rows = history_rows(client)

    assert rows[0] == HEADER
    for row, report in zip(rows[1:], [completed, failed], strict=True):
        assert row == [
            report["id"],
            report["started_at"],
            report["state"],
            report["robot_model"],
            str(report["submitted_actions"]),
            str(report["successful_steps"]),
            str(len(report["cleaned_tiles"])),
            str(report["duration_ms"]),
        ]
    assert [row[2] for row in rows[1:]] == ["completed", "error"]


def test_creation_order_is_kept_with_identical_timestamps(app: FastAPI, client: TestClient) -> None:
    use_service(app, CleaningService(clock=FakeClock(*([T0] * 10))))
    load_map(client, "map.txt", "o")
    ids = [clean(client).json()["id"] for _ in range(5)]

    rows = history_rows(client)

    assert [row[0] for row in rows[1:]] == ids
    assert {row[1] for row in rows[1:]} == {"2026-07-11T09:30:00.000Z"}


def test_history_survives_loading_a_new_map(client: TestClient) -> None:
    load_map(client, "map.txt", "o")
    report_id = clean(client).json()["id"]

    load_map(client, "map.txt", "oo")

    assert [row[0] for row in history_rows(client)[1:]] == [report_id]


def test_rejected_requests_are_not_recorded(client: TestClient) -> None:
    clean(client)
    load_map(client, "map.txt", "ox")
    clean(client, start={"x": 1, "y": 0})
    clean(client, robot_model="deluxe")

    assert history_rows(client) == [HEADER]
