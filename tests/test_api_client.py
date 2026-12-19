
from unittest.mock import Mock, patch

import pytest

from frontend.utils.api_client import APIClient, APIClientError


def test_api_client_rejects_invalid_url():
    with pytest.raises(APIClientError):
        APIClient("ftp://localhost:8000")


def test_api_client_rejects_url_credentials():
    with pytest.raises(APIClientError):
        APIClient("http://user:password@localhost:8000")


def test_api_client_sends_authentication_header():
    client = APIClient(
        "http://localhost:8000",
        api_token="test-token"
    )

    assert client.headers["X-API-Key"] == "test-token"


@patch("frontend.utils.api_client.requests.get")
def test_health_check_success(mock_get):
    mock_response = Mock()
    mock_response.json.return_value = {
        "status": "healthy",
        "application": "AI Research Agent",
        "version": "1.0.0"
    }

    mock_get.return_value = mock_response

    client = APIClient("http://localhost:8000")

    result = client.health_check()

    assert result["status"] == "healthy"


@patch("frontend.utils.api_client.requests.post")
def test_research_success(mock_post):
    mock_response = Mock()
    mock_response.ok = True
    mock_response.json.return_value = {
        "task": "Research Agentic AI.",
        "report": "Research report.",
        "sources": [],
        "statistics": {
            "searches": 1,
            "extraction_attempts": 0,
            "total_sources": 0,
            "successful_extractions": 0
        }
    }

    mock_post.return_value = mock_response

    client = APIClient(
        "http://localhost:8000",
        api_token="test-token"
    )

    result = client.conduct_research(
        "Research Agentic AI.",
        2
    )

    assert result["task"] == "Research Agentic AI."
    assert result["report"] == "Research report."

    sent_headers = mock_post.call_args.kwargs["headers"]
    assert sent_headers["X-API-Key"] == "test-token"


@patch("frontend.utils.api_client.requests.post")
def test_research_rejects_incomplete_response(mock_post):
    mock_response = Mock()
    mock_response.ok = True
    mock_response.json.return_value = {
        "task": "Research Agentic AI."
    }

    mock_post.return_value = mock_response

    client = APIClient("http://localhost:8000")

    with pytest.raises(APIClientError):
        client.conduct_research("Research Agentic AI.", 2)


def test_research_rejects_invalid_iterations():
    client = APIClient("http://localhost:8000")

    with pytest.raises(APIClientError):
        client.conduct_research("Research Agentic AI.", 0)
