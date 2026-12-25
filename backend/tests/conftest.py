# Shared setup for all tests. pytest loads this file automatically.
import os
import tempfile


# Must come before importing the app, so tests never touch notes.db.
# Don't point TEST_DATABASE_URL at a real database: every test empties it.
_tmp = tempfile.mkdtemp().replace("\\", "/")
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ.pop("REDIS_URL", None)  # tests never touch your real Redis

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

PASSWORD = "password123"


@pytest.fixture
def client():
    """Sends requests to the app. Every test starts with an empty database."""
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def login_as(client):
    """login_as("a@example.com") registers that user and returns their login header."""
    def _login_as(email):
        client.post("/register", json={"email": email, "password": PASSWORD})
        res = client.post("/login", data={"username": email, "password": PASSWORD})
        return {"Authorization": f"Bearer {res.json()['access_token']}"}
    return _login_as


@pytest.fixture
def alice(login_as):
    return login_as("alice@example.com")


@pytest.fixture
def bob(login_as):
    return login_as("bob@example.com")