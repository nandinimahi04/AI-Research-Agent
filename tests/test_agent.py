
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from agent.agent import run_agent


def create_response(content=None, tool_calls=None):
    message = SimpleNamespace(
        content=content,
        tool_calls=tool_calls,
        model_dump=lambda **kwargs: {
            "role": "assistant",
            "content": content
        }
    )

    return SimpleNamespace(
        choices=[
            SimpleNamespace(message=message)
        ]
    )


@patch("agent.agent.get_llm_client")
def test_final_report_generated_when_agent_stops(mock_get_client):

    mock_client = MagicMock()

    mock_get_client.return_value = (
        mock_client,
        "test-model"
    )

    # First response: agent stops without requesting tools.
    # Second response: final report synthesis.
    mock_client.chat.completions.create.side_effect = [
        create_response(content="Research completed."),
        create_response(content="Final research report.")
    ]

    result = run_agent(
        "Research Agentic AI."
    )

    assert isinstance(result, dict)

    assert result["task"] == "Research Agentic AI."
    assert result["report"] == "Final research report."
    assert result["sources"] == []

    assert result["statistics"]["searches"] == 0
    assert result["statistics"]["extraction_attempts"] == 0
    assert result["statistics"]["total_sources"] == 0

    # One call for the agent and one for final synthesis.
    assert mock_client.chat.completions.create.call_count == 2


def test_empty_research_task():

    with pytest.raises(ValueError):
        run_agent("")


def test_whitespace_research_task():

    with pytest.raises(ValueError):
        run_agent("   ")


@patch("agent.agent.get_llm_client")
def test_invalid_iteration_limit(mock_get_client):

    with pytest.raises(ValueError):
        run_agent(
            "Research Agentic AI.",
            max_iterations=0
        )

    mock_get_client.assert_not_called()
