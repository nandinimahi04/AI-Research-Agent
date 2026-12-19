
import pytest

from agent.source_manager import SourceManager


@pytest.fixture
def manager():
    return SourceManager()


def sample_results():
    return [
        {
            "title": "What is Agentic AI?",
            "url": "https://example.com/agentic-ai",
            "snippet": "An introduction to agentic AI."
        },
        {
            "title": "AI Agents Explained",
            "url": "https://example.org/ai-agents",
            "snippet": "An overview of AI agents."
        }
    ]


def test_add_search_results(manager):
    sources = manager.add_search_results(sample_results())

    assert len(sources) == 2
    assert manager.get_source_count() == 2
    assert sources[0]["source_id"] == 1
    assert sources[0]["extraction_status"] == "pending"


def test_duplicate_url_is_not_added(manager):
    manager.add_search_results(sample_results())

    duplicate = [
        {
            "title": "Updated title",
            "url": "https://EXAMPLE.com/agentic-ai#section",
            "snippet": "Updated snippet"
        }
    ]

    manager.add_search_results(duplicate)

    assert manager.get_source_count() == 2


def test_extraction_success(manager):
    manager.add_search_results(sample_results())

    source = manager.mark_extraction_success(
        "https://example.com/agentic-ai",
        "Full extracted webpage content."
    )

    assert source["extraction_status"] == "success"
    assert source["extracted_content"] == "Full extracted webpage content."
    assert len(manager.get_successful_sources()) == 1


def test_extraction_failure(manager):
    manager.add_search_results(sample_results())

    source = manager.mark_extraction_failed(
        "https://example.com/agentic-ai",
        "Extraction service unavailable."
    )

    assert source["extraction_status"] == "failed"
    assert source["extraction_error"] == "Extraction service unavailable."


def test_unregistered_url_rejected(manager):
    with pytest.raises(ValueError):
        manager.mark_extraction_success(
            "https://unknown.com",
            "Some content."
        )


def test_empty_extracted_content_rejected(manager):
    manager.add_search_results(sample_results())

    with pytest.raises(ValueError):
        manager.mark_extraction_success(
            "https://example.com/agentic-ai",
            ""
        )


def test_invalid_scheme_ignored(manager):
    manager.add_search_results([
        {
            "title": "Invalid",
            "url": "file:///etc/passwd",
            "snippet": "Invalid URL"
        }
    ])

    assert manager.get_source_count() == 0
    assert manager.get_all_sources() == []


def test_clear(manager):
    manager.add_search_results(sample_results())

    manager.clear()

    assert manager.get_source_count() == 0
    assert manager.get_all_sources() == []
