
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit


class SourceManager:
    """
    Maintains research sources and their extraction status.

    Each URL is stored only once.
    Search snippets and extracted webpage content are
    maintained separately.
    """

    def __init__(self):
        self._sources = {}
        self._url_index = {}
        self._next_source_id = 1

    @staticmethod
    def _normalize_url(url: str) -> str:
        if not isinstance(url, str) or not url.strip():
            raise ValueError("Source URL cannot be empty.")

        url = url.strip()

        try:
            parsed = urlsplit(url)

            if parsed.scheme.lower() not in ("http", "https"):
                raise ValueError("Only HTTP and HTTPS URLs are allowed.")

            if not parsed.hostname:
                raise ValueError("Invalid source URL.")

            if parsed.username or parsed.password:
                raise ValueError("URLs containing credentials are not allowed.")

            if parsed.port is not None and not 1 <= parsed.port <= 65535:
                raise ValueError("Invalid URL port.")

            normalized = urlunsplit((
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                parsed.path or "/",
                parsed.query,
                ""
            ))

            return normalized

        except ValueError:
            raise
        except Exception as error:
            raise ValueError("Invalid source URL.") from error

    def add_search_results(self, results: list[dict]) -> list[dict]:
        """
        Register search results.

        Duplicate URLs are not registered again.
        Existing source metadata is preserved.
        """

        if not isinstance(results, list):
            raise ValueError("Search results must be a list.")

        added_sources = []

        for result in results:

            if not isinstance(result, dict):
                continue

            url = result.get("url", "")

            try:
                normalized_url = self._normalize_url(url)
            except ValueError:
                continue

            if normalized_url in self._url_index:
                source_id = self._url_index[normalized_url]
                source = self._sources[source_id]

                if not source["title"] and result.get("title"):
                    source["title"] = result["title"]

                if not source["snippet"] and result.get("snippet"):
                    source["snippet"] = result["snippet"]

                continue

            source_id = self._next_source_id
            self._next_source_id += 1

            source = {
                "source_id": source_id,
                "title": str(result.get("title", "")),
                "url": normalized_url,
                "snippet": str(result.get("snippet", "")),
                "extracted_content": "",
                "extraction_status": "pending",
                "extraction_error": None,
                "source_type": "web",
                "created_at": datetime.now(timezone.utc).isoformat()
            }

            self._sources[source_id] = source
            self._url_index[normalized_url] = source_id

            added_sources.append(source.copy())

        return added_sources

    def mark_extraction_success(
        self,
        url: str,
        content: str,
        extracted_url: str | None = None
    ) -> dict:
        """Store successfully extracted webpage content."""

        normalized_url = self._normalize_url(url)

        source_id = self._url_index.get(normalized_url)

        if source_id is None:
            raise ValueError("Source was not registered through search.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Extracted content cannot be empty.")

        source = self._sources[source_id]

        source["extracted_content"] = content
        source["extraction_status"] = "success"
        source["extraction_error"] = None

        if extracted_url:
            extracted_normalized = self._normalize_url(extracted_url)

            if extracted_normalized != normalized_url:
                raise ValueError(
                    "Extracted URL does not match the registered source."
                )

        return source.copy()

    def mark_extraction_failed(self, url: str, error: str) -> dict:
        """Record an extraction failure without losing source metadata."""

        normalized_url = self._normalize_url(url)

        source_id = self._url_index.get(normalized_url)

        if source_id is None:
            raise ValueError("Source was not registered through search.")

        source = self._sources[source_id]

        source["extraction_status"] = "failed"
        source["extraction_error"] = str(error)
        source["extracted_content"] = ""

        return source.copy()

    def get_source(self, source_id: int) -> dict | None:
        source = self._sources.get(source_id)
        return source.copy() if source else None

    def get_source_by_url(self, url: str) -> dict | None:
        normalized_url = self._normalize_url(url)
        source_id = self._url_index.get(normalized_url)

        if source_id is None:
            return None

        return self._sources[source_id].copy()

    def get_all_sources(self) -> list[dict]:
        return [
            source.copy()
            for source in self._sources.values()
        ]

    def get_successful_sources(self) -> list[dict]:
        return [
            source.copy()
            for source in self._sources.values()
            if source["extraction_status"] == "success"
        ]

    def get_source_count(self) -> int:
        return len(self._sources)

    def clear(self):
        """Clear all sources for a new research task."""

        self._sources.clear()
        self._url_index.clear()
        self._next_source_id = 1
