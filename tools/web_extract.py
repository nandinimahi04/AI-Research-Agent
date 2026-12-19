import ipaddress
import re
from urllib.parse import urlsplit

from tavily import TavilyClient

from config.settings import get_settings


BLOCKED_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
    ".test",
    ".invalid",
    ".example",
    ".home",
    ".lan",
)

ALLOWED_PORTS = {
    "http": 80,
    "https": 443,
}


def validate_url(url: str) -> str:
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL cannot be empty.")

    url = url.strip()

    if len(url) > 2048:
        raise ValueError("URL is too long.")

    if any(ord(character) < 32 for character in url):
        raise ValueError("URL contains invalid characters.")

    if "\\" in url:
        raise ValueError("URLs containing backslashes are not allowed.")

    try:
        parsed = urlsplit(url)

        scheme = parsed.scheme.lower()

        if scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS URLs are allowed.")

        if not parsed.netloc or not parsed.hostname:
            raise ValueError("Invalid URL hostname.")

        if parsed.username is not None or parsed.password is not None:
            raise ValueError("URLs containing credentials are not allowed.")

        hostname = parsed.hostname.rstrip(".").lower()

        if not hostname:
            raise ValueError("Invalid URL hostname.")

        try:
            port = parsed.port
        except ValueError as error:
            raise ValueError("Invalid URL port.") from error

        if port is not None and port != ALLOWED_PORTS[scheme]:
            raise ValueError("Non-standard URL ports are not allowed.")

        if hostname == "localhost" or any(
            hostname.endswith(suffix) for suffix in BLOCKED_SUFFIXES
        ):
            raise ValueError("Local or reserved hostnames are not allowed.")

        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            address = None

        if address is not None:
            if not address.is_global:
                raise ValueError(
                    "Private or non-public IP addresses are not allowed."
                )
        else:
            try:
                hostname = hostname.encode("idna").decode("ascii")
            except UnicodeError as error:
                raise ValueError("Invalid URL hostname.") from error

            if "." not in hostname:
                raise ValueError("Single-label hostnames are not allowed.")

            labels = hostname.split(".")

            if any(
                not label
                or len(label) > 63
                or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
                for label in labels
            ):
                raise ValueError("Invalid URL hostname.")

        return url

    except ValueError:
        raise
    except Exception as error:
        raise ValueError("Invalid URL.") from error


def web_extract(url: str) -> dict:
    url = validate_url(url)
    settings = get_settings()

    if not settings.tavily_api_key:
        raise ValueError("TAVILY_API_KEY is not configured.")

    try:
        client = TavilyClient(
            api_key=settings.tavily_api_key.get_secret_value()
        )

        response = client.extract(urls=[url])
        results = response.get("results", [])

        if not results:
            return {
                "success": False,
                "url": url,
                "content": "",
                "error": "No webpage content could be extracted.",
            }

        extracted = results[0]
        extracted_url = extracted.get("url") or url
        content = extracted.get("raw_content") or ""

        # Treat the returned URL as untrusted metadata.
        try:
            extracted_url = validate_url(extracted_url)
        except ValueError:
            extracted_url = url

        content = content[:settings.max_extracted_chars]

        return {
            "success": bool(content.strip()),
            "url": extracted_url,
            "content": content,
            "error": (
                None
                if content.strip()
                else "The extracted webpage contained no readable content."
            ),
        }

    except Exception as error:
        raise RuntimeError(
            "Webpage extraction service failed."
        ) from error