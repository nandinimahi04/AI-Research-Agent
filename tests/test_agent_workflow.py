
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from agent.agent import run_agent


def create_tool_call(call_id, name, arguments):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(
            name=name,
            arguments=json.dumps(arguments)
        )
    )


def create_response(content=None, tool_calls=None):
    serialized_calls = None

    if tool_calls:
        serialized_calls = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments
                }
            }
            for call in tool_calls
        ]

    message_data = {
        "role": "assistant",
        "content": content,
        "tool_calls": serialized_calls
    }

    message = SimpleNamespace(
        content=content,
        tool_calls=tool_calls,
        model_dump=lambda **kwargs: message_data
    )

    return SimpleNamespace(
        choices=[SimpleNamespace(message=message)]
    )


def mock_settings():
    return SimpleNamespace(
        max_iterations=3,
        max_searches=2,
        max_extractions=2,
        tavily_max_results=3,
        temperature=0.2,
        max_output_tokens=1000
    )


@patch("agent.agent.get_settings", side_effect=mock_settings)
@patch("agent.agent.execute_tool")
@patch("agent.agent.get_llm_client")
def test_complete_search_and_extraction_workflow(
    mock_get_client,
    mock_execute_tool,
    mock_get_settings
):
    url = "https://example.com/research"

    mock_execute_tool.side_effect = [
        [
            {
                "title": "Research Article",
                "url": url,
                "snippet": "An article about AI research."
            }
        ],
        {
            "success": True,
            "url": url,
            "content": "Detailed extracted research content.",
            "error": None
        }
    ]

    mock_client = MagicMock()

    mock_client.chat.completions.create.side_effect = [
        create_response(
            tool_calls=[
                create_tool_call(
                    "call_search",
                    "web_search",
                    {
                        "query": "AI research",
                        "max_results": 3
                    }
                )
            ]
        ),
        create_response(
            tool_calls=[
                create_tool_call(
                    "call_extract",
                    "web_extract",
                    {"url": url}
                )
            ]
        ),
        create_response(content="Research tools completed."),
        create_response(content="Final research report.")
    ]

    mock_get_client.return_value = (mock_client, "test-model")

    result = run_agent(
        "Research AI.",
        max_iterations=3
    )

    assert result["report"] == "Final research report."
    assert result["statistics"]["searches"] == 1
    assert result["statistics"]["extraction_attempts"] == 1
    assert result["statistics"]["total_sources"] == 1
    assert result["statistics"]["successful_extractions"] == 1

    assert result["sources"][0]["url"] == url
    assert result["sources"][0]["extraction_status"] == "success"
    assert (
        result["sources"][0]["extracted_content"]
        == "Detailed extracted research content."
    )

    assert mock_execute_tool.call_count == 2


@patch("agent.agent.get_settings", side_effect=mock_settings)
@patch("agent.agent.execute_tool")
@patch("agent.agent.get_llm_client")
def test_rejects_unregistered_extraction_url(
    mock_get_client,
    mock_execute_tool,
    mock_get_settings
):
    mock_client = MagicMock()

    mock_client.chat.completions.create.side_effect = [
        create_response(
            tool_calls=[
                create_tool_call(
                    "call_extract",
                    "web_extract",
                    {"url": "https://unknown.com/article"}
                )
            ]
        ),
        create_response(content="No valid sources collected."),
        create_response(content="Final report.")
    ]

    mock_get_client.return_value = (mock_client, "test-model")

    result = run_agent(
        "Research AI.",
        max_iterations=2
    )

    assert result["statistics"]["extraction_attempts"] == 0
    assert result["statistics"]["total_sources"] == 0
    mock_execute_tool.assert_not_called()


@patch("agent.agent.get_settings", side_effect=mock_settings)
@patch("agent.agent.execute_tool")
@patch("agent.agent.get_llm_client")
def test_duplicate_search_query_is_rejected(
    mock_get_client,
    mock_execute_tool,
    mock_get_settings
):
    mock_execute_tool.return_value = [
        {
            "title": "AI Research",
            "url": "https://example.com/ai",
            "snippet": "AI research article."
        }
    ]

    search_call = lambda call_id: create_tool_call(
        call_id,
        "web_search",
        {
            "query": "AI research",
            "max_results": 3
        }
    )

    mock_client = MagicMock()

    mock_client.chat.completions.create.side_effect = [
        create_response(tool_calls=[search_call("call_1")]),
        create_response(tool_calls=[search_call("call_2")]),
        create_response(content="Research completed."),
        create_response(content="Final report.")
    ]

    mock_get_client.return_value = (mock_client, "test-model")

    result = run_agent(
        "Research AI.",
        max_iterations=3
    )

    assert result["statistics"]["searches"] == 1
    assert result["statistics"]["total_sources"] == 1

    assert mock_execute_tool.call_count == 1


@patch("agent.agent.get_settings", side_effect=mock_settings)
@patch("agent.agent.execute_tool")
@patch("agent.agent.get_llm_client")
def test_final_report_receives_collected_evidence(
    mock_get_client,
    mock_execute_tool,
    mock_get_settings
):
    url = "https://example.com/evidence"

    mock_execute_tool.return_value = [
        {
            "title": "Evidence Article",
            "url": url,
            "snippet": "Supporting evidence."
        }
    ]

    mock_client = MagicMock()

    mock_client.chat.completions.create.side_effect = [
        create_response(
            tool_calls=[
                create_tool_call(
                    "call_search",
                    "web_search",
                    {
                        "query": "AI evidence",
                        "max_results": 3
                    }
                )
            ]
        ),
        create_response(content="Search completed."),
        create_response(content="Final report based on evidence.")
    ]

    mock_get_client.return_value = (mock_client, "test-model")

    result = run_agent(
        "Research AI evidence.",
        max_iterations=2
    )

    final_call = mock_client.chat.completions.create.call_args_list[-1]

    final_messages = final_call.kwargs["messages"]
    final_user_prompt = final_messages[-1]["content"]

    assert "Evidence Article" in final_user_prompt
    assert url in final_user_prompt
    assert "Supporting evidence." in final_user_prompt

    assert result["report"] == "Final report based on evidence."
