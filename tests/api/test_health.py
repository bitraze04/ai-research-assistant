from sqlalchemy.exc import OperationalError

from app.infrastructure.database.session import get_db
from app.main import app


class BrokenDatabase:
    def execute(self, *_):
        raise OperationalError("SELECT 1", {}, Exception("connection refused to secret-host"))


def test_ready_when_the_database_answers(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_not_ready_but_still_healthy_when_the_database_is_down(client):
    app.dependency_overrides[get_db] = BrokenDatabase
    response = client.get("/ready")
    assert response.status_code == 503
    assert "secret-host" not in response.text
    assert client.get("/health").status_code == 200
