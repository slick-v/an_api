from sqlalchemy.exc import OperationalError

from app.database import get_db
from app.main import app


def test_app_and_database_are_ready(client):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200


def test_database_down_returns_503(client):
    def broken_db():
        raise OperationalError("SELECT 1", {}, Exception("database is down"))

    app.dependency_overrides[get_db] = broken_db
    assert client.get("/ready").status_code == 503
    assert client.get("/health").status_code == 200  # the app itself is still alive