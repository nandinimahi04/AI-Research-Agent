
from urllib.parse import urlsplit

import requests


class APIClientError(Exception):
    """Raised when communication with the backend fails."""


class APIClient:
    def __init__(
        self,
        base_url: str,
        timeout: int = 180,
        api_token: str | None = None
    ):
        parsed = urlsplit(base_url)

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            raise APIClientError("Invalid backend API URL.")

        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.headers = {}

        if api_token:
            self.headers["X-API-Key"] = api_token

    @staticmethod
    def _validate_json_object(response: requests.Response) -> dict:
        try:
            data = response.json()
        except ValueError as error:
            raise APIClientError(
                "The backend returned invalid JSON."
            ) from error

        if not isinstance(data, dict):
            raise APIClientError(
                "The backend returned an unexpected response format."
            )

        return data

    def health_check(self) -> dict:
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=10
            )
            response.raise_for_status()

            data = self._validate_json_object(response)

            if data.get("status") != "healthy":
                raise APIClientError(
                    "The backend health check returned an unexpected status."
                )

            return data

        except requests.Timeout as error:
            raise APIClientError(
                "The backend health check timed out."
            ) from error

        except requests.ConnectionError as error:
            raise APIClientError(
                "Unable to connect to the backend. "
                "Check whether the FastAPI server is running."
            ) from error

        except requests.RequestException as error:
            raise APIClientError(
                "A network error occurred during the health check."
            ) from error

    def conduct_research(
        self,
        task: str,
        max_iterations: int
    ) -> dict:

        if not isinstance(task, str) or not task.strip():
            raise APIClientError("Research task cannot be empty.")

        if (
            not isinstance(max_iterations, int)
            or isinstance(max_iterations, bool)
            or not 1 <= max_iterations <= 10
        ):
            raise APIClientError("Invalid maximum iteration value.")

        payload = {
            "task": task.strip(),
            "max_iterations": max_iterations
        }

        try:
            response = requests.post(
                f"{self.base_url}/research",
                json=payload,
                headers=self.headers,
                timeout=self.timeout
            )

            if not response.ok:
                try:
                    error_data = response.json()
                    detail = error_data.get(
                        "detail",
                        "Research request failed."
                    )
                except ValueError:
                    detail = "The backend returned an invalid error response."

                if isinstance(detail, list):
                    detail = "; ".join(
                        str(item.get("msg", item))
                        if isinstance(item, dict)
                        else str(item)
                        for item in detail
                    )

                raise APIClientError(str(detail))

            data = self._validate_json_object(response)

            required_fields = {
                "task",
                "report",
                "sources",
                "statistics"
            }

            if not required_fields.issubset(data):
                raise APIClientError(
                    "The backend research response is incomplete."
                )

            if (
                not isinstance(data["task"], str)
                or not isinstance(data["report"], str)
                or not isinstance(data["sources"], list)
                or not isinstance(data["statistics"], dict)
            ):
                raise APIClientError(
                    "The backend research response has invalid field types."
                )

            return data

        except requests.Timeout as error:
            raise APIClientError(
                "The research request timed out. "
                "Try again or increase the backend timeout."
            ) from error

        except requests.ConnectionError as error:
            raise APIClientError(
                "Could not connect to the research backend."
            ) from error

        except requests.RequestException as error:
            raise APIClientError(
                "A network error occurred while contacting the backend."
            ) from error
