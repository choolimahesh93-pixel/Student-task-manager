import pytest

from app import create_app


@pytest.fixture
def db_path(tmp_path):
    """Provide an isolated temporary SQLite database path per test."""
    return str(tmp_path / "test_tasks.db")


@pytest.fixture
def app(db_path):
    """Create a Flask application configured for isolated testing."""
    return create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": db_path,
            "SECRET_KEY": "test-secret-key",
        }
    )


@pytest.fixture
def client(app):
    """Provide a Flask test client."""
    return app.test_client()
