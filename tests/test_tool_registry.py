
from unittest.mock import patch

import pytest

from tools.tool_registry import TOOLS, execute_tool


def test_registered_tools():
    names = [
        tool["function"]["name"]
        for tool in TOOLS
    ]

    assert "web_search" in names
    assert "web_extract" in names


@patch("tools.tool_registry.web_search")
def test_execute_web_search(mock_search):
    mock_search.return_value = [
        {
            "title": "Agentic AI",
            "url": "https://example.com/article",
            "snippet": "Research content"
        }
    ]

    result = execute_tool(
        "web_search",
        {
            "query": "Agentic AI",
            "max_results": 3
        }
    )

    assert len(result) == 1
    assert result[0]["title"] == "Agentic AI"

    mock_search.assert_called_once_with(
        query="Agentic AI",
        max_results=3
    )


def test_unknown_tool():
    with pytest.raises(ValueError):
        execute_tool("unknown_tool", {})


def test_invalid_arguments_type():
    with pytest.raises(ValueError):
        execute_tool("web_search", "invalid")


def test_unexpected_search_argument():
    with pytest.raises(ValueError):
        execute_tool(
            "web_search",
            {
                "query": "Agentic AI",
                "unexpected": "value"
            }
        )
