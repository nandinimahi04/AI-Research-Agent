
from urllib.parse import urlsplit, urlunsplit

from tavily import TavilyClient

from config.settings import get_settings


def sanitize_url(url: str) -> str:
    if not isinstance(url, str) or not url.strip():
        return ""

    try:
        parsed = urlsplit(url.strip())

        if parsed.scheme.lower() not in ("http", "https"):
            return ""

        if not parsed.hostname:
            return ""

        if parsed.username or parsed.password:
            return ""

        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            return ""

        return urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc,
            parsed.path or "/",
            parsed.query,
            ""
        ))

    except ValueError:
        return ""


def web_search(query: str, max_results: int = 3) -> list:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(max_results, int) or isinstance(max_results, bool):
        raise ValueError("max_results must be an integer.")

    if not 1 <= max_results <= 10:
        raise ValueError("max_results must be between 1 and 10.")

    settings = get_settings()

    if not settings.tavily_api_key:
        raise ValueError("TAVILY_API_KEY is not configured.")

    try:
        client = TavilyClient(
            api_key=settings.tavily_api_key.get_secret_value()
        )

        response = client.search(
            query=query.strip(),
            search_depth="basic",
            max_results=min(
                max_results,
                settings.tavily_max_results
            ),
            include_answer=False
        )

        formatted_results = []

        for result in response.get("results", []):
            url = sanitize_url(result.get("url", ""))

            if not url:
                continue

            formatted_results.append({
                "title": str(result.get("title", ""))[:300],
                "url": url,
                "snippet": str(result.get("content", ""))[:700]
            })

        return formatted_results

    except Exception as error:
        raise RuntimeError(
            "Web search service failed. Check the API configuration "
            "and service availability."
        ) from error
