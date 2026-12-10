import csv
import io
from datetime import UTC, datetime, timedelta

from app.api.history_csv import HEADER, render_history_csv
from app.domain.geometry import Position
from app.domain.robots import RobotModel
from app.domain.session import Collision, SessionResult
from app.services.reports import SessionReport

T0 = datetime(2026, 7, 11, 9, 30, 0, tzinfo=UTC)


def report(
    report_id: str = "d911422c-18a1-423b-8284-d8c70f769489",
    collision: Collision | None = None,
    robot_model: RobotModel = RobotModel.BASIC,
) -> SessionReport:
    return SessionReport(
        id=report_id,
        started_at=T0,
        finished_at=T0 + timedelta(milliseconds=12),
        robot_model=robot_model,
        result=SessionResult(
            submitted_actions=2,
            successful_steps=3,
            cleaned_tiles=(Position(0, 0), Position(1, 0), Position(2, 0), Position(2, 1)),
            final_position=Position(2, 1),
            collision=collision,
        ),
    )


def test_header_has_the_contract_column_order() -> None:
    assert HEADER == (
        "id",
        "started_at",
        "state",
        "robot_model",
        "submitted_actions",
        "successful_steps",
        "cleaned_tiles",
        "duration_ms",
    )


def test_empty_history_is_just_the_header_line() -> None:
    assert render_history_csv([]) == (
        "id,started_at,state,robot_model,submitted_actions,successful_steps,"
        "cleaned_tiles,duration_ms\r\n"
    )


def test_renders_the_assignment_example_row() -> None:
    lines = render_history_csv([report()]).split("\r\n")

    assert lines[1] == (
        "d911422c-18a1-423b-8284-d8c70f769489,2026-07-11T09:30:00.000Z,completed,basic,2,3,4,12"
    )


def test_error_sessions_are_included_with_their_state() -> None:
    failed = report(collision=Collision(Position(3, 0), off_map=False))

    row = render_history_csv([failed]).split("\r\n")[1]

    assert row.split(",")[2] == "error"


def test_rows_keep_the_given_order() -> None:
    reports = [report("a"), report("b", robot_model=RobotModel.PREMIUM), report("c")]

    rows = list(csv.reader(io.StringIO(render_history_csv(reports))))

    assert [row[0] for row in rows[1:]] == ["a", "b", "c"]
    assert rows[2][3] == "premium"


def test_lines_end_with_crlf_as_rfc_4180_specifies() -> None:
    text = render_history_csv([report("a"), report("b")])

    assert text.count("\r\n") == 3
    assert text.endswith("\r\n")
