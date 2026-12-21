from fastapi.testclient import TestClient

from src import app


def test_home_endpoint_is_available():
    with TestClient(app, base_url="http://localhost") as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome, Its our home page......."}
