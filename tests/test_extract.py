from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from pydantic import SecretStr

import tools.web_extract as extraction


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "ftp://example.com",
        "file:///etc/passwd",
        "http://localhost",
        "http://localhost.local",
        "http://127.0.0.1",
        "http://192.168.1.10",
        "http://10.0.0.1",
        "http://169.254.169.254",
        "http://service.internal",
        "http://server.local",
        "http://intranet",
        "http://example.com:8080",
        "https://user:password@example.com",
        "https://example.com\\@127.0.0.1",
        "https://example.com:invalid",
    ],
)
def test_validate_url_rejects_unsafe_urls(url):
    with pytest.raises(ValueError):
        extraction.validate_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com",
        "http://example.com",
        "https://www.microsoft.com/en-us/",
        "https://example.com:443/path",
        "http://example.com:80/path",
    ],
)
def test_validate_url_accepts_public_urls(url):
    assert extraction.validate_url(url) == url


def test_validate_url_rejects_oversized_url():
    url = "https://example.com/" + ("a" * 2048)

    with pytest.raises(ValueError):
        extraction.validate_url(url)


def test_web_extract_success(monkeypatch):
    mock_client = MagicMock()

    mock_client.extract.return_value = {
        "results": [
            {
                "url": "https://example.com/research",
                "raw_content": "Extracted research content.",
            }
        ]
    }

    monkeypatch.setattr(
        extraction,
        "TavilyClient",
        lambda **kwargs: mock_client,
    )

    monkeypatch.setattr(
        extraction,
        "get_settings",
        lambda: SimpleNamespace(
            tavily_api_key=SecretStr("test-key"),
            max_extracted_chars=3500,
        ),
    )

    result = extraction.web_extract("https://example.com/research")

    assert result["success"] is True
    assert result["url"] == "https://example.com/research"
    assert result["content"] == "Extracted research content."
    assert result["error"] is None

    mock_client.extract.assert_called_once_with(
        urls=["https://example.com/research"]
    )


def test_web_extract_handles_empty_results(monkeypatch):
    mock_client = MagicMock()
    mock_client.extract.return_value = {"results": []}

    monkeypatch.setattr(
        extraction,
        "TavilyClient",
        lambda **kwargs: mock_client,
    )

    monkeypatch.setattr(
        extraction,
        "get_settings",
        lambda: SimpleNamespace(
            tavily_api_key=SecretStr("test-key"),
            max_extracted_chars=3500,
        ),
    )

    result = extraction.web_extract("https://example.com")

    assert result["success"] is False
    assert result["content"] == ""
    assert result["error"] is not None


def test_web_extract_truncates_content(monkeypatch):
    mock_client = MagicMock()
    mock_client.extract.return_value = {
        "results": [
            {
                "url": "https://example.com",
                "raw_content": "A" * 1000,
            }
        ]
    }

    monkeypatch.setattr(
        extraction,
        "TavilyClient",
        lambda **kwargs: mock_client,
    )

    monkeypatch.setattr(
        extraction,
        "get_settings",
        lambda: SimpleNamespace(
            tavily_api_key=SecretStr("test-key"),
            max_extracted_chars=100,
        ),
    )

    result = extraction.web_extract("https://example.com")

    assert len(result["content"]) == 100


def test_web_extract_rejects_missing_api_key(monkeypatch):
    monkeypatch.setattr(
        extraction,
        "get_settings",
        lambda: SimpleNamespace(
            tavily_api_key=None,
            max_extracted_chars=3500,
        ),
    )

    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        extraction.web_extract("https://example.com")


def test_web_extract_handles_service_failure(monkeypatch):
    mock_client = MagicMock()
    mock_client.extract.side_effect = Exception("Internal details")

    monkeypatch.setattr(
        extraction,
        "TavilyClient",
        lambda **kwargs: mock_client,
    )

    monkeypatch.setattr(
        extraction,
        "get_settings",
        lambda: SimpleNamespace(
            tavily_api_key=SecretStr("test-key"),
            max_extracted_chars=3500,
        ),
    )

    with pytest.raises(RuntimeError, match="Webpage extraction service failed"):
        extraction.web_extract("https://example.com")