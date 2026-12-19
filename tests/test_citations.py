from agent.citations import (
    build_citation_registry,
    render_citations,
    validate_citations
)


def make_source(
    source_id,
    status="success",
    content="Extracted research evidence."
):
    return {
        "source_id": source_id,
        "title": f"Source {source_id}",
        "url": f"https://example.com/source-{source_id}",
        "snippet": "Research snippet.",
        "extracted_content": content,
        "extraction_status": status
    }


def test_registry_contains_successfully_extracted_sources():
    sources = [
        make_source(1),
        make_source(2, status="pending"),
        make_source(3, status="failed")
    ]

    registry = build_citation_registry(sources)

    assert list(registry.keys()) == [1]


def test_valid_citation_is_rendered_as_link():
    sources = [make_source(1)]

    result = render_citations(
        "This claim is supported by [S1].",
        sources
    )

    assert (
        "[S1](https://example.com/source-1)"
        in result
    )


def test_unknown_citation_is_not_linked():
    sources = [make_source(1)]

    result = render_citations(
        "This claim references [S99].",
        sources
    )

    assert "[S99]" in result
    assert "[S99](" not in result


def test_pending_source_cannot_be_cited():
    sources = [
        make_source(1, status="pending")
    ]

    result = render_citations(
        "This claim references [S1].",
        sources
    )

    assert result == "This claim references [S1]."


def test_empty_extracted_content_cannot_be_cited():
    sources = [
        make_source(1, content="   ")
    ]

    result = render_citations(
        "This claim references [S1].",
        sources
    )

    assert result == "This claim references [S1]."


def test_multiple_citations_are_validated():
    sources = [
        make_source(1),
        make_source(2)
    ]

    audit = validate_citations(
        "First claim [S1]. Second claim [S2].",
        sources
    )

    assert audit["total_citations"] == 2
    assert audit["valid_source_ids"] == [1, 2]
    assert audit["invalid_source_ids"] == []


def test_duplicate_citations_are_counted_correctly():
    sources = [make_source(1)]

    audit = validate_citations(
        "Claim one [S1]. Claim two [S1].",
        sources
    )

    assert audit["total_citations"] == 2
    assert audit["unique_citations"] == 1
    assert audit["valid_source_ids"] == [1]


def test_unknown_citation_is_reported():
    sources = [make_source(1)]

    audit = validate_citations(
        "Claim [S1]. Another claim [S99].",
        sources
    )

    assert audit["valid_source_ids"] == [1]
    assert audit["invalid_source_ids"] == [99]


def test_report_without_citations_remains_unchanged():
    report = "A report without inline citations."

    assert render_citations(report, []) == report

    audit = validate_citations(report, [])

    assert audit["has_citations"] is False
    assert audit["total_citations"] == 0


def test_invalid_url_is_not_registered():
    source = make_source(1)
    source["url"] = "javascript:alert(1)"

    registry = build_citation_registry([source])

    assert registry == {}


def test_fullwidth_citation_is_rendered_as_link():
    sources = [
        {
            "source_id": 5,
            "url": "https://example.com/article",
            "extraction_status": "success",
            "extracted_content": "Research evidence."
        }
    ]

    report = "Traditional agents use rules 【S5】."

    result = render_citations(report, sources)

    assert result == (
        "Traditional agents use rules "
        "[S5](https://example.com/article)."
    )


def test_fullwidth_citation_is_validated():
    sources = [
        {
            "source_id": 5,
            "url": "https://example.com/article",
            "extraction_status": "success",
            "extracted_content": "Research evidence."
        }
    ]

    result = validate_citations("Evidence 【S5】.", sources)

    assert result["valid_source_ids"] == [5]
    assert result["invalid_source_ids"] == []
    assert result["citation_count"] == 1