from fastapi.testclient import TestClient
from pydantic import SecretStr

from api.main import app
from api.dependencies import (
    get_research_agent,
    _request_timestamps,
    _rate_limit_lock
)
from config.settings import get_settings


get_settings().api_auth_token = SecretStr("test-api-token")

client = TestClient(
    app,
    headers={"X-API-Key": "test-api-token"}
)

unauthenticated_client = TestClient(app)

def mock_research_agent(
    user_task: str,
    max_iterations: int | None = None
):
    return {
        "task": user_task,
        "report": "This is a mocked research report.",
        "sources": [
            {
                "source_id": 1,
                "title": "Example Research",
                "url": "https://example.com/research",
                "snippet": "Example research snippet.",
                "extracted_content": "Example extracted content.",
                "extraction_status": "success",
                "extraction_error": None,
                "source_type": "web",
                "created_at": "2026-12-19T10:00:00"
            }
        ],
        "statistics": {
            "searches": 1,
            "extraction_attempts": 1,
            "total_sources": 1,
            "successful_extractions": 1
        }
    }


def override_research_agent():
    return mock_research_agent


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert "AI Research Agent API is running." in response.json()["message"]


def test_research_endpoint():
    app.dependency_overrides[get_research_agent] = override_research_agent

    try:
        response = client.post(
            "/research",
            json={
                "task": "Research Agentic AI.",
                "max_iterations": 2
            }
        )

        assert response.status_code == 200

        data = response.json()

        assert data["task"] == "Research Agentic AI."
        assert data["report"] == "This is a mocked research report."
        assert len(data["sources"]) == 1
        assert data["statistics"]["total_sources"] == 1

    finally:
        app.dependency_overrides.clear()


def test_research_rejects_empty_task():
    response = client.post(
        "/research",
        json={"task": ""}
    )

    assert response.status_code == 422


def test_research_rejects_short_task():
    response = client.post(
        "/research",
        json={"task": "AI"}
    )

    assert response.status_code == 422


def test_research_rejects_invalid_iteration_limit():
    response = client.post(
        "/research",
        json={
            "task": "Research Agentic AI.",
            "max_iterations": 0
        }
    )

    assert response.status_code == 422


def test_research_rejects_unexpected_fields():
    response = client.post(
        "/research",
        json={
            "task": "Research Agentic AI.",
            "unexpected": "value"
        }
    )

    assert response.status_code == 422


def test_agent_validation_error():
    def failing_agent(user_task, max_iterations=None):
        raise ValueError("Invalid research request.")

    app.dependency_overrides[get_research_agent] = lambda: failing_agent

    try:
        response = client.post(
            "/research",
            json={"task": "Research Agentic AI."}
        )

        assert response.status_code == 400
        assert response.json()["detail"] == "Invalid research request."

    finally:
        app.dependency_overrides.clear()


def test_agent_runtime_error():
    def failing_agent(user_task, max_iterations=None):
        raise RuntimeError("External service failed.")

    app.dependency_overrides[get_research_agent] = lambda: failing_agent

    try:
        response = client.post(
            "/research",
            json={"task": "Research Agentic AI."}
        )

        assert response.status_code == 502
        assert response.json()["detail"] == (
            "The research service could not complete the request."
        )

    finally:
        app.dependency_overrides.clear()


def test_unexpected_agent_error():
    def failing_agent(user_task, max_iterations=None):
        raise Exception("Internal details.")

    app.dependency_overrides[get_research_agent] = lambda: failing_agent

    try:
        response = client.post(
            "/research",
            json={"task": "Research Agentic AI."}
        )

        assert response.status_code == 500
        assert "Internal details." not in response.text

    finally:
        app.dependency_overrides.clear()


def test_research_rejects_missing_api_key():
    response = unauthenticated_client.post(
        "/research",
        json={"task": "Research Agentic AI."}
    )

    assert response.status_code == 401


def test_research_rejects_invalid_api_key():
    response = TestClient(
        app,
        headers={"X-API-Key": "wrong-token"}
    ).post(
        "/research",
        json={"task": "Research Agentic AI."}
    )

    assert response.status_code == 401


def test_health_endpoint_does_not_require_api_key():
    response = unauthenticated_client.get("/health")

    assert response.status_code == 200


def test_research_rate_limit():
    settings = get_settings()
    original_limit = settings.api_rate_limit_requests

    settings.api_rate_limit_requests = 1

    with _rate_limit_lock:
        _request_timestamps.clear()

    app.dependency_overrides[get_research_agent] = (
        override_research_agent
    )

    try:
        first_response = client.post(
            "/research",
            json={"task": "Research Agentic AI."}
        )

        second_response = client.post(
            "/research",
            json={"task": "Research machine learning."}
        )

        assert first_response.status_code == 200
        assert second_response.status_code == 429
        assert "Retry-After" in second_response.headers

    finally:
        settings.api_rate_limit_requests = original_limit

        with _rate_limit_lock:
            _request_timestamps.clear()

        app.dependency_overrides.clear()
