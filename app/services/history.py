from app.services.reports import SessionReport


class SessionHistory:
    """In-memory, append-only log of session reports in creation order."""

    def __init__(self) -> None:
        self._reports: list[SessionReport] = []

    def add(self, report: SessionReport) -> None:
        self._reports.append(report)

    def all(self) -> list[SessionReport]:
        """All reports, oldest first. Returns a copy, so callers cannot alter the log."""
        return list(self._reports)
