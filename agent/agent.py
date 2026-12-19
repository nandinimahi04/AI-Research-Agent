import json

from agent.llm import get_llm_client
from agent.prompts import (
    AGENT_SYSTEM_PROMPT,
    FINAL_REPORT_PROMPT
)
from agent.source_manager import SourceManager
from config.settings import get_settings
from tools.tool_registry import TOOLS, execute_tool
from agent.citations import render_citations, validate_citations


def run_agent(user_task: str, max_iterations: int | None = None) -> dict:

    if not isinstance(user_task, str) or not user_task.strip():
        raise ValueError("Research task cannot be empty.")

    settings = get_settings()

    iterations = (
        max_iterations
        if max_iterations is not None
        else settings.max_iterations
    )

    if (
        not isinstance(iterations, int)
        or isinstance(iterations, bool)
        or not 1 <= iterations <= settings.max_iterations
    ):
        raise ValueError(
            f"max_iterations must be between 1 and "
            f"{settings.max_iterations}."
        )

    client, model = get_llm_client()

    source_manager = SourceManager()

    messages = [
        {
            "role": "system",
            "content": AGENT_SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": user_task.strip()
        }
    ]

    searched_queries = set()
    attempted_urls = set()
    available_urls = set()

    search_count = 0
    extraction_count = 0

    for iteration in range(iterations):

        print(f"\nAgent iteration: {iteration + 1}")

        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=settings.temperature
        )

        assistant_message = response.choices[0].message

        tool_calls = assistant_message.tool_calls

        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

        if not tool_calls:
            print("Agent finished requesting tools.")
            break

        ordered_calls = sorted(
            tool_calls,
            key=lambda call: (
                0 if call.function.name == "web_search" else 1
            )
        )

        for tool_call in ordered_calls:

            tool_name = tool_call.function.name

            print(f"Tool requested: {tool_name}")

            try:
                arguments = json.loads(
                    tool_call.function.arguments
                )

                if not isinstance(arguments, dict):
                    raise ValueError("Tool arguments must be a JSON object.")

                # SEARCH

                if tool_name == "web_search":

                    if search_count >= settings.max_searches:
                        raise ValueError("Search limit reached.")

                    query = arguments.get("query")

                    if not isinstance(query, str) or not query.strip():
                        raise ValueError("Invalid search query.")

                    query = query.strip()

                    normalized_query = " ".join(
                        query.casefold().split()
                    )

                    if normalized_query in searched_queries:
                        raise ValueError("Duplicate search query.")

                    max_results = arguments.get("max_results", 3)

                    if (
                        not isinstance(max_results, int)
                        or isinstance(max_results, bool)
                        or not 1 <= max_results <= 10
                    ):
                        raise ValueError("Invalid max_results.")

                    searched_queries.add(normalized_query)
                    search_count += 1

                    result = execute_tool(
                        tool_name,
                        {
                            "query": query,
                            "max_results": min(
                                max_results,
                                settings.tavily_max_results
                            )
                        }
                    )

                    source_manager.add_search_results(result)

                    for item in result:
                        available_urls.add(item["url"])

                    tool_output = {
                        "success": True,
                        "results": result
                    }

                    print(f"Search completed: {len(result)} results.")

                # EXTRACTION

                elif tool_name == "web_extract":

                    if extraction_count >= settings.max_extractions:
                        raise ValueError("Extraction limit reached.")

                    url = arguments.get("url")

                    if not isinstance(url, str) or not url.strip():
                        raise ValueError("Invalid extraction URL.")

                    url = url.strip()

                    if url not in available_urls:
                        raise ValueError(
                            "Extraction URL was not returned by web_search."
                        )

                    if url in attempted_urls:
                        raise ValueError("URL extraction already attempted.")

                    attempted_urls.add(url)
                    extraction_count += 1

                    result = execute_tool(
                        tool_name,
                        {"url": url}
                    )

                    if not result.get("success"):
                        source_manager.mark_extraction_failed(
                            url,
                            result.get("error") or "Extraction failed."
                        )

                        raise RuntimeError(
                            result.get("error") or "Extraction failed."
                        )

                    source_manager.mark_extraction_success(
                        url=url,
                        content=result["content"],
                        extracted_url=result.get("url")
                    )

                    tool_output = {
                        "success": True,
                        "results": result
                    }

                    print("Webpage extracted successfully.")

                else:
                    raise ValueError("Unsupported tool requested.")

            except Exception as error:

                print(f"Tool error: {error}")

                if tool_name == "web_extract":
                    failed_url = None

                    try:
                        failed_url = arguments.get("url")
                    except Exception:
                        pass

                    if (
                        isinstance(failed_url, str)
                        and failed_url in available_urls
                        and failed_url in attempted_urls
                    ):
                        try:
                            source = source_manager.get_source_by_url(
                                failed_url
                            )

                            if source and source["extraction_status"] == "pending":
                                source_manager.mark_extraction_failed(
                                    failed_url,
                                    "Extraction attempt failed."
                                )
                        except ValueError:
                            pass

                tool_output = {
                    "success": False,
                    "error": str(error)
                }

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(
                    tool_output,
                    ensure_ascii=False
                )
            })

    # ALWAYS GENERATE FINAL REPORT

    print("\nGenerating final research report...")

    sources = source_manager.get_all_sources()

    evidence = {
        "sources": sources,
        "search_count": search_count,
        "extraction_count": extraction_count
    }

    final_response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": FINAL_REPORT_PROMPT
            },
            {
                "role": "user",
                "content": (
                    f"Research question:\n{user_task}\n\n"
                    "Collected research evidence:\n"
                    f"{json.dumps(evidence, ensure_ascii=False)}"
                )
            }
        ],
        temperature=settings.temperature,
        max_tokens=settings.max_output_tokens
    )

    report = (
        final_response.choices[0].message.content
        or "Unable to generate the research report."
    )

    citation_audit = validate_citations(report, sources)

    report = render_citations(report, sources)

    if citation_audit["invalid_source_ids"]:
        invalid_ids = ", ".join(
            f"[S{source_id}]"
            for source_id in citation_audit["invalid_source_ids"]
        )

        report += (
            "\n\n---\n"
            "### Citation Review\n\n"
            f"The following citation references could not be verified "
            f"against successfully extracted sources: {invalid_ids}.\n"
            "Please review these references before relying on the claims."
        )

    return {
        "task": user_task,
        "report": report,
        "sources": sources,
        "statistics": {
            "searches": search_count,
            "extraction_attempts": extraction_count,
            "total_sources": len(sources),
            "successful_extractions": len(
                source_manager.get_successful_sources()
            )
        }
    }