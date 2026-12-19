
from unittest.mock import patch

import pytest

from tools.tool_registry import execute_tool


@patch("tools.tool_registry.web_extract")
def test_execute_web_extract(mock_extract):
    mock_extract.return_value = {
        "success": True,
        "url": "https://example.com/article",
        "content": "Extracted research content",
        "error": None
    }

    result = execute_tool(
        "web_extract",
        {"url": "https://example.com/article"}
    )

    assert result["success"] is True
    assert result["content"] == "Extracted research content"

    mock_extract.assert_called_once_with(
        url="https://example.com/article"
    )


def test_missing_extraction_url():
    with pytest.raises(ValueError):
        execute_tool("web_extract", {})


def test_unexpected_extraction_argument():
    with pytest.raises(ValueError):
        execute_tool(
            "web_extract",
            {
                "url": "https://example.com",
                "extra": "value"
            }
        )
