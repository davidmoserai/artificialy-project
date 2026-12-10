from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """A client bound to a fresh application instance, so tests never share state."""
    with TestClient(create_app()) as test_client:
        yield test_client
