import re
from urllib.parse import urlsplit


CITATION_PATTERN = re.compile(r"[\[【]S(\d+)[\]】]")


def build_citation_registry(sources: list[dict]) -> dict[int, dict]:
    """
    Build a registry containing only successfully extracted sources.
    """
    registry = {}

    for source in sources:
        source_id = source.get("source_id")
        url = source.get("url", "")
        content = source.get("extracted_content", "")

        if (
            isinstance(source_id, int)
            and not isinstance(source_id, bool)
            and source.get("extraction_status") == "success"
            and isinstance(content, str)
            and content.strip()
            and isinstance(url, str)
            and url.startswith(("https://", "http://"))
        ):
            parsed = urlsplit(url)

            if parsed.scheme in {"http", "https"} and parsed.netloc:
                registry[source_id] = source

    return registry


def validate_citations(report: str, sources: list[dict]) -> dict:
    """
    Validate citation IDs against successfully extracted sources.
    This validates source identity, not whether a source supports a claim.
    """
    registry = build_citation_registry(sources)

    citation_ids = [
        int(match)
        for match in CITATION_PATTERN.findall(report)
    ]

    unique_ids = sorted(set(citation_ids))

    valid_ids = [
        source_id
        for source_id in unique_ids
        if source_id in registry
    ]

    invalid_ids = [
        source_id
        for source_id in unique_ids
        if source_id not in registry
    ]

    return {
        "total_citations": len(citation_ids),
        "unique_citations": len(unique_ids),
        "valid_source_ids": valid_ids,
        "invalid_source_ids": invalid_ids,
        "citation_count": len(valid_ids),
        "has_citations": bool(citation_ids),
    }


def render_citations(report: str, sources: list[dict]) -> str:
    """
    Convert valid citation tokens into Markdown links.

    Invalid citations remain visible and are not linked.
    """
    registry = build_citation_registry(sources)

    def replace_citation(match):
        source_id = int(match.group(1))
        source = registry.get(source_id)

        if source is None:
            return match.group(0)

        url = source["url"]

        # Escape Markdown link delimiters in the URL.
        safe_url = (
            url.replace("\\", "%5C")
            .replace("(", "%28")
            .replace(")", "%29")
            .replace(" ", "%20")
        )

        return f"[S{source_id}]({safe_url})"

    return CITATION_PATTERN.sub(replace_citation, report)