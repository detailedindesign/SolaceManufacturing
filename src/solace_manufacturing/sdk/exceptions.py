"""SolaceSentry SDK exception classes.

Maps HTTP error responses from the SolaceSentry REST API to typed Python exceptions
for structured error handling by SDK consumers.
"""

from __future__ import annotations

from typing import Any


class SentryError(Exception):
    """Base exception for all SolaceSentry API errors.

    Attributes:
        status_code: HTTP status code from the API response.
        message: Human-readable error description.
        response_body: Raw response body, if available.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        response_body: Any = None,
    ) -> None:
        self.status_code = status_code
        self.message = message
        self.response_body = response_body
        super().__init__(message)

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(status_code={self.status_code!r}, message={self.message!r})"
        )


class SentryAuthError(SentryError):
    """Raised when the API returns 401 Unauthorized or 403 Forbidden.

    Typically indicates a missing, invalid, or revoked API key, or
    insufficient permissions for the requested resource.
    """


class SentryNotFoundError(SentryError):
    """Raised when the API returns 404 Not Found.

    The requested resource (project, observation, record, etc.) does not exist
    or is not accessible with the current credentials.
    """


class SentryRateLimitError(SentryError):
    """Raised when the API returns 429 Too Many Requests.

    Attributes:
        retry_after: Number of seconds to wait before retrying, parsed from
            the ``Retry-After`` response header. May be ``None`` if the header
            is absent.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = 429,
        response_body: Any = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(
            message,
            status_code=status_code,
            response_body=response_body,
        )
        self.retry_after = retry_after

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"status_code={self.status_code!r}, "
            f"message={self.message!r}, "
            f"retry_after={self.retry_after!r})"
        )


class SentryValidationError(SentryError):
    """Raised when the API returns 422 Unprocessable Entity.

    Indicates that the request payload failed server-side validation.
    ``response_body`` usually contains field-level error details.
    """


class SentryServerError(SentryError):
    """Raised when the API returns a 5xx status code.

    Represents an internal error on the SolaceSentry service side.  These are
    generally transient and safe to retry with exponential back-off.
    """


# ---------------------------------------------------------------------------
# Utility: map an HTTP status code to the appropriate exception class
# ---------------------------------------------------------------------------

_STATUS_TO_EXCEPTION: dict[int, type[SentryError]] = {
    401: SentryAuthError,
    403: SentryAuthError,
    404: SentryNotFoundError,
    422: SentryValidationError,
    429: SentryRateLimitError,
}


def exception_for_status(
    status_code: int,
    message: str,
    *,
    response_body: Any = None,
    retry_after: float | None = None,
) -> SentryError:
    """Return the most specific exception instance for *status_code*.

    This factory is used internally by :class:`SolaceSentryClient` to convert
    non-2xx HTTP responses into typed exceptions.
    """
    exc_cls = _STATUS_TO_EXCEPTION.get(status_code)

    if exc_cls is SentryRateLimitError:
        return SentryRateLimitError(
            message,
            status_code=status_code,
            response_body=response_body,
            retry_after=retry_after,
        )

    if exc_cls is not None:
        return exc_cls(
            message,
            status_code=status_code,
            response_body=response_body,
        )

    if 500 <= status_code < 600:
        return SentryServerError(
            message,
            status_code=status_code,
            response_body=response_body,
        )

    # Fallback for any other non-2xx status codes
    return SentryError(
        message,
        status_code=status_code,
        response_body=response_body,
    )
