"""Render session history as RFC 4180 CSV."""

import csv
import io
from collections.abc import Iterable

from app.api.formatting import format_timestamp
from app.services.reports import SessionReport

HEADER = (
    "id",
    "started_at",
    "state",
    "robot_model",
    "submitted_actions",
    "successful_steps",
    "cleaned_tiles",
    "duration_ms",
)


def render_history_csv(reports: Iterable[SessionReport]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(HEADER)
    writer.writerows(_row(report) for report in reports)
    return buffer.getvalue()


def _row(report: SessionReport) -> tuple[str | int, ...]:
    result = report.result
    return (
        report.id,
        format_timestamp(report.started_at),
        report.state,
        report.robot_model,
        result.submitted_actions,
        result.successful_steps,
        len(result.cleaned_tiles),
        report.duration_ms,
    )
