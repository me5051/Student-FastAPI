from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_documentation():
    response = client.get("/docs")
    assert response.status_code == 200
