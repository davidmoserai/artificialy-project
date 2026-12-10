from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.services.cleaning_service import CleaningService
from tests.api.helpers import T0, clean, history_ids, load_map, use_service
from tests.fakes import FakeClock


class TestCompletedSession:
    def test_returns_the_full_report(self, app: FastAPI, client: TestClient) -> None:
        use_service(app, CleaningService(clock=FakeClock(T0, T0 + timedelta(milliseconds=12))))
        load_map(client, "map.txt", "oooo\noooo\n")

        response = clean(
            client,
            actions=[{"direction": "east", "steps": 2}, {"direction": "south", "steps": 1}],
        )

        assert response.status_code == 200
        body = response.json()
        assert body.pop("id")
        assert body == {
            "started_at": "2026-07-11T09:30:00.000Z",
            "finished_at": "2026-07-11T09:30:00.012Z",
            "state": "completed",
            "robot_model": "basic",
            "submitted_actions": 2,
            "successful_steps": 3,
            "cleaned_tiles": [
                {"x": 0, "y": 0},
                {"x": 1, "y": 0},
                {"x": 2, "y": 0},
                {"x": 2, "y": 1},
            ],
            "final_position": {"x": 2, "y": 1},
            "duration_ms": 12,
            "error": None,
        }

    def test_empty_actions_process_only_the_start_tile(self, client: TestClient) -> None:
        load_map(client, "map.txt", "oo")

        body = clean(client, start={"x": 1, "y": 0}, actions=[]).json()

        assert body["state"] == "completed"
        assert body["submitted_actions"] == 0
        assert body["successful_steps"] == 0
        assert body["cleaned_tiles"] == [{"x": 1, "y": 0}]
        assert body["final_position"] == {"x": 1, "y": 0}

    def test_real_clock_timestamps_are_rfc3339_utc(self, client: TestClient) -> None:
        load_map(client, "map.txt", "o")

        body = clean(client).json()

        started = datetime.fromisoformat(body["started_at"])
        finished = datetime.fromisoformat(body["finished_at"])
        assert body["started_at"].endswith("Z")
        assert started.utcoffset() == timedelta(0)
        assert finished >= started
        assert isinstance(body["duration_ms"], int)
        assert body["duration_ms"] >= 0


class TestPremiumRobot:
    ONE_ROW_MAP = (
        '{"rows": 1, "cols": 2, "tiles": ['
        '{"x": 0, "y": 0, "walkable": true, "dirty": true},'
        '{"x": 1, "y": 0, "walkable": true, "dirty": false}]}'
    )

    def test_assignment_example(self, client: TestClient) -> None:
        load_map(client, "map.json", self.ONE_ROW_MAP)
        east_once = [{"direction": "east", "steps": 1}]

        first = clean(client, robot_model="premium", actions=east_once).json()
        second = clean(client, robot_model="premium", actions=east_once).json()

        assert first["cleaned_tiles"] == [{"x": 0, "y": 0}]
        assert second["cleaned_tiles"] == []

    def test_reloading_the_map_makes_tiles_dirty_again(self, client: TestClient) -> None:
        load_map(client, "map.json", self.ONE_ROW_MAP)
        clean(client, robot_model="premium")

        load_map(client, "map.json", self.ONE_ROW_MAP)
        body = clean(client, robot_model="premium").json()

        assert body["cleaned_tiles"] == [{"x": 0, "y": 0}]

    def test_basic_robot_repeats_revisited_tiles(self, client: TestClient) -> None:
        load_map(client, "map.txt", "oo")

        body = clean(
            client,
            actions=[{"direction": "east", "steps": 1}, {"direction": "west", "steps": 1}],
        ).json()

        assert body["cleaned_tiles"] == [{"x": 0, "y": 0}, {"x": 1, "y": 0}, {"x": 0, "y": 0}]


class TestCollision:
    def test_obstacle_returns_409_with_an_error_report(self, client: TestClient) -> None:
        load_map(client, "map.txt", "ooxo")

        response = clean(
            client,
            actions=[{"direction": "east", "steps": 3}, {"direction": "west", "steps": 1}],
        )

        assert response.status_code == 409
        body = response.json()
        assert body["state"] == "error"
        assert body["submitted_actions"] == 2
        assert body["successful_steps"] == 1
        assert body["cleaned_tiles"] == [{"x": 0, "y": 0}, {"x": 1, "y": 0}]
        assert body["final_position"] == {"x": 1, "y": 0}
        assert body["error"]["code"] == "collision"
        assert body["error"]["message"]
        assert body["error"]["position"] == {"x": 2, "y": 0}

    def test_error_report_has_the_same_fields_as_a_completed_one(self, client: TestClient) -> None:
        load_map(client, "map.txt", "ox")

        completed = clean(client).json()
        failed = clean(client, actions=[{"direction": "east", "steps": 1}]).json()

        assert failed.keys() == completed.keys()

    def test_leaving_the_map_reports_the_outside_coordinate(self, client: TestClient) -> None:
        load_map(client, "map.txt", "oo")

        response = clean(client, actions=[{"direction": "north", "steps": 1}])

        assert response.status_code == 409
        assert response.json()["error"]["position"] == {"x": 0, "y": -1}
        assert response.json()["error"]["message"]

    def test_cleaning_before_a_collision_persists(self, client: TestClient) -> None:
        load_map(client, "map.txt", "oox")
        clean(client, robot_model="premium", actions=[{"direction": "east", "steps": 5}])

        body = clean(client, robot_model="premium", actions=[{"direction": "east", "steps": 1}])

        assert body.json()["cleaned_tiles"] == []


class TestNoMap:
    def test_valid_request_without_a_map_returns_409(self, client: TestClient) -> None:
        response = clean(client)

        assert response.status_code == 409
        assert response.json()["detail"]


class TestInvalidRequest:
    @pytest.mark.parametrize("missing", ["start", "robot_model", "actions"])
    def test_required_fields(self, client: TestClient, missing: str) -> None:
        load_map(client, "map.txt", "oo")
        body = {"start": {"x": 0, "y": 0}, "robot_model": "basic", "actions": []}
        del body[missing]

        assert client.post("/clean", json=body).status_code == 422

    @pytest.mark.parametrize(
        "overrides",
        [
            pytest.param({"robot_model": "deluxe"}, id="unknown-model"),
            pytest.param({"robot_model": "Basic"}, id="model-wrong-case"),
            pytest.param({"actions": None}, id="null-actions"),
            pytest.param({"actions": {}}, id="actions-not-a-list"),
            pytest.param({"actions": [{"direction": "up", "steps": 1}]}, id="unknown-direction"),
            pytest.param({"actions": [{"direction": "North", "steps": 1}]}, id="direction-case"),
            pytest.param({"actions": [{"steps": 1}]}, id="missing-direction"),
            pytest.param({"actions": [{"direction": "east"}]}, id="missing-steps"),
            pytest.param({"actions": [{"direction": "east", "steps": 0}]}, id="zero-steps"),
            pytest.param({"actions": [{"direction": "east", "steps": -1}]}, id="negative-steps"),
            pytest.param({"actions": [{"direction": "east", "steps": 1.5}]}, id="float-steps"),
            pytest.param({"actions": [{"direction": "east", "steps": 1.0}]}, id="whole-float"),
            pytest.param({"actions": [{"direction": "east", "steps": "1"}]}, id="string-steps"),
            pytest.param({"actions": [{"direction": "east", "steps": True}]}, id="bool-steps"),
            pytest.param({"start": {"x": 0}}, id="start-missing-y"),
            pytest.param({"start": {"x": 0.5, "y": 0}}, id="float-coordinate"),
            pytest.param({"start": {"x": "0", "y": 0}}, id="string-coordinate"),
            pytest.param({"start": [0, 0]}, id="start-not-an-object"),
        ],
    )
    def test_malformed_body_returns_422(
        self, client: TestClient, overrides: dict[str, Any]
    ) -> None:
        load_map(client, "map.txt", "oo")
        body = {"start": {"x": 0, "y": 0}, "robot_model": "basic", "actions": [], **overrides}

        assert client.post("/clean", json=body).status_code == 422

    def test_body_that_is_not_json_returns_422(self, client: TestClient) -> None:
        load_map(client, "map.txt", "oo")

        response = client.post(
            "/clean", content=b"not json", headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422

    def test_malformed_body_without_a_map_returns_422(self, client: TestClient) -> None:
        assert clean(client, robot_model="deluxe").status_code == 422

    @pytest.mark.parametrize(
        "start",
        [
            {"x": 1, "y": 0},
            {"x": -1, "y": 0},
            {"x": 0, "y": -1},
            {"x": 2, "y": 0},
            {"x": 0, "y": 9},
        ],
    )
    def test_start_outside_the_map_or_on_a_wall_returns_422(
        self, client: TestClient, start: dict[str, int]
    ) -> None:
        load_map(client, "map.txt", "ox")

        response = clean(client, start=start)

        assert response.status_code == 422
        assert history_ids(client) == []
