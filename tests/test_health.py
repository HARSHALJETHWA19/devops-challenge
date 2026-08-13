from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["version"] == "1.0.0"


def test_liveness():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
