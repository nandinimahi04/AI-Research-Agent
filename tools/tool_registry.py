
from tools.web_search import web_search
from tools.web_extract import web_extract


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for relevant research sources.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Focused research search query."
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of search results."
                    }
                },
                "required": ["query"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_extract",
            "description": (
                "Extract webpage content from an exact URL "
                "returned by web_search."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Exact URL returned by web_search."
                    }
                },
                "required": ["url"],
                "additionalProperties": False
            }
        }
    }
]


def execute_tool(tool_name: str, arguments: dict):
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a dictionary.")

    if tool_name == "web_search":
        allowed = {"query", "max_results"}

        if set(arguments) - allowed:
            raise ValueError("Unexpected web_search arguments.")

        query = arguments.get("query")

        if not isinstance(query, str) or not query.strip():
            raise ValueError("A valid search query is required.")

        max_results = arguments.get("max_results", 3)

        if (
            not isinstance(max_results, int)
            or isinstance(max_results, bool)
            or not 1 <= max_results <= 10
        ):
            raise ValueError("Invalid max_results value.")

        return web_search(
            query=query,
            max_results=max_results
        )

    if tool_name == "web_extract":
        allowed = {"url"}

        if set(arguments) - allowed:
            raise ValueError("Unexpected web_extract arguments.")

        url = arguments.get("url")

        if not isinstance(url, str) or not url.strip():
            raise ValueError("A valid extraction URL is required.")

        return web_extract(url=url)

    raise ValueError(f"Unknown tool: {tool_name}")
