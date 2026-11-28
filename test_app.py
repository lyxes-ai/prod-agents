from fastapi.testclient import TestClient
from unittest.mock import patch

from app import app

client = TestClient(app=app)


def test_info_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"app": "My FastAPI Application", "version": "1.0.0"}


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200

    assert response.json() == {"status": "healthy"}


@patch(target="app.agent")
def test_generate_tagline(mock_agent):
    mock_agent.return_value = "AI makes life easier"

    response = client.get(
        "/generate_tagline", params={"topic": "AI", "audience": "Developers"}
    )

    assert response.status_code == 200

    assert response.json() == {"tagline": "AI makes life easier"}

    mock_agent.assert_called_once_with("AI", "Developers")
