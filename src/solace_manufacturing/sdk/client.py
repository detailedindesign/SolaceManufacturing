"""SolaceSentry API client.

Central entry-point for all SolaceSentry REST API interactions.  Manages
authentication, HTTP transport via :mod:`httpx`, automatic retries with
exponential back-off (via :mod:`tenacity`), and structured error handling.

Example usage::

    from solace_manufacturing.sdk import SolaceSentryClient

    client = SolaceSentryClient(api_key="sk_prod_abc123...")
    projects = client.projects.list()
    obs = client.observations.create(
        project_id=projects[0].id,
        payload={"temperature": 72.1},
        source_type="sensor",
        source_id="thermocouple-04",
        observation_type="temperature_reading",
    )
    result = client.inference.run(projects[0].id, [obs.id])
    print(result.classification)
"""

from __future__ import annotations

import logging
from functools import cached_property
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from solace_manufacturing.sdk.auth import load_api_key, validate_api_key_format
from solace_manufacturing.sdk.endpoints.expectations import ExpectationsEndpoint
from solace_manufacturing.sdk.endpoints.inference import InferenceEndpoint
from solace_manufacturing.sdk.endpoints.interpret import InterpretEndpoint
from solace_manufacturing.sdk.endpoints.observations import ObservationsEndpoint
from solace_manufacturing.sdk.endpoints.projects import ProjectsEndpoint
from solace_manufacturing.sdk.endpoints.records import RecordsEndpoint
from solace_manufacturing.sdk.exceptions import (
    SentryRateLimitError,
    SentryServerError,
    exception_for_status,
)

logger = logging.getLogger("solace_manufacturing.sdk")

_DEFAULT_BASE_URL = "https://solacesentry.com/api"
_DEFAULT_TIMEOUT = 30.0
_DEFAULT_MAX_RETRIES = 3

# User-Agent header so the API can identify SDK traffic.
_USER_AGENT = "SolaceSentry-Python-SDK/1.0"


def _is_retryable(exc: BaseException) -> bool:
    """Return ``True`` if *exc* is a retryable SolaceSentry error."""
    return isinstance(exc, SentryRateLimitError | SentryServerError)


class SolaceSentryClient:
    """High-level client for the SolaceSentry REST API.

    Parameters
    ----------
    api_key:
        SolaceSentry API key.  If ``None``, the key is resolved automatically
        via :func:`~solace_manufacturing.sdk.auth.load_api_key` (environment
        variable, then config file).
    base_url:
        API base URL.  Defaults to ``https://solacesentry.com/api``.
    timeout:
        Request timeout in seconds.  Defaults to 30.
    max_retries:
        Maximum retry attempts for transient failures (429 / 5xx).
        Defaults to 3.
    validate_key:
        When ``True`` (default), the API key format is validated before the
        first request.  Set to ``False`` to skip format validation.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str = _DEFAULT_BASE_URL,
        timeout: float = _DEFAULT_TIMEOUT,
        max_retries: int = _DEFAULT_MAX_RETRIES,
        validate_key: bool = True,
    ) -> None:
        self._api_key = api_key or load_api_key()
        if validate_key:
            validate_api_key_format(self._api_key)

        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._max_retries = max_retries

        self._http_client = httpx.Client(
            base_url=self._base_url,
            timeout=httpx.Timeout(timeout),
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": _USER_AGENT,
            },
            follow_redirects=True,
        )

    # ------------------------------------------------------------------
    # Context-manager support for deterministic resource cleanup
    # ------------------------------------------------------------------

    def __enter__(self) -> SolaceSentryClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP transport and release resources."""
        self._http_client.close()

    # ------------------------------------------------------------------
    # Core request method with retry and error handling
    # ------------------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: Any | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        """Send an HTTP request with automatic retry on transient failures.

        Parameters
        ----------
        method:
            HTTP method (``GET``, ``POST``, ``PATCH``, ``DELETE``, etc.).
        path:
            URL path relative to *base_url* (e.g. ``/v1/projects``).
        json:
            JSON-serializable request body.
        params:
            Query-string parameters.
        headers:
            Additional request headers (merged with defaults).

        Returns
        -------
        Any
            Parsed JSON response body.

        Raises
        ------
        SentryAuthError
            On 401/403.
        SentryNotFoundError
            On 404.
        SentryValidationError
            On 422.
        SentryRateLimitError
            On 429.
        SentryServerError
            On 5xx.
        SentryError
            On any other non-2xx status.
        """

        @retry(
            retry=retry_if_exception(_is_retryable),
            stop=stop_after_attempt(self._max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=30),
            reraise=True,
        )
        def _do_request() -> httpx.Response:
            response = self._http_client.request(
                method,
                path,
                json=json,
                params=params,
                headers=headers,
            )
            if response.is_success:
                return response

            # ----- error handling -----
            self._raise_for_status(response)
            # _raise_for_status always raises; this line is unreachable but
            # satisfies the type checker.
            return response  # pragma: no cover

        response = _do_request()

        # Parse rate-limit headers for informational logging even on success.
        self._log_rate_limit_headers(response)

        if response.status_code == 204:
            return None
        return response.json()

    # ------------------------------------------------------------------
    # Error handling
    # ------------------------------------------------------------------

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        """Convert a non-2xx *response* into the appropriate SDK exception."""
        status = response.status_code

        # Try to extract a human-readable message from the JSON body.
        try:
            body = response.json()
            message = body.get("detail") or body.get("message") or body.get("error", "")
        except Exception:
            body = response.text
            message = str(body)

        if not message:
            message = f"HTTP {status}: {response.reason_phrase}"

        # Parse Retry-After header for 429 responses.
        retry_after: float | None = None
        if status == 429:
            raw = response.headers.get("Retry-After") or response.headers.get("retry-after")
            if raw is not None:
                try:
                    retry_after = float(raw)
                except (ValueError, TypeError):
                    retry_after = None

        raise exception_for_status(
            status,
            str(message),
            response_body=body,
            retry_after=retry_after,
        )

    # ------------------------------------------------------------------
    # Rate-limit header parsing
    # ------------------------------------------------------------------

    @staticmethod
    def _log_rate_limit_headers(response: httpx.Response) -> None:
        """Log rate-limit information when headers are present."""
        limit = response.headers.get("X-RateLimit-Limit")
        remaining = response.headers.get("X-RateLimit-Remaining")
        reset = response.headers.get("X-RateLimit-Reset")

        if limit is not None or remaining is not None:
            logger.debug(
                "Rate limit: %s/%s remaining, resets at %s",
                remaining,
                limit,
                reset,
            )

    # ------------------------------------------------------------------
    # Internal HTTP client (used by endpoint classes)
    # ------------------------------------------------------------------

    @property
    def http_client(self) -> httpx.Client:
        """Return the underlying :class:`httpx.Client`.

        Endpoint classes receive this client so they can make requests through
        the same transport, connection pool, and default headers.
        """
        return self._http_client

    # ------------------------------------------------------------------
    # Endpoint accessors (lazily instantiated, cached)
    # ------------------------------------------------------------------

    @cached_property
    def projects(self) -> ProjectsEndpoint:
        """Access the projects endpoint."""
        return ProjectsEndpoint(self._http_client, self._base_url)

    @cached_property
    def observations(self) -> ObservationsEndpoint:
        """Access the observations endpoint."""
        return ObservationsEndpoint(self._http_client, self._base_url)

    @cached_property
    def expectations(self) -> ExpectationsEndpoint:
        """Access the expectations endpoint."""
        return ExpectationsEndpoint(self._http_client, self._base_url)

    @cached_property
    def inference(self) -> InferenceEndpoint:
        """Access the inference endpoint."""
        return InferenceEndpoint(self._http_client, self._base_url)

    @cached_property
    def records(self) -> RecordsEndpoint:
        """Access the records endpoint."""
        return RecordsEndpoint(self._http_client, self._base_url)

    @cached_property
    def interpret(self) -> InterpretEndpoint:
        """Access the interpret endpoint."""
        return InterpretEndpoint(self._http_client, self._base_url)

    # ------------------------------------------------------------------
    # repr
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        masked = f"{self._api_key[:8]}...{self._api_key[-4:]}" if len(self._api_key) > 12 else "***"
        return f"SolaceSentryClient(base_url={self._base_url!r}, api_key={masked!r})"
