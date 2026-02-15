"""Interpret endpoint for the SolaceSentry SDK.

Provides operations against ``/v1/projects/{project_id}/interpret``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from solace_manufacturing.sdk.models import InterpretRequest, InterpretResponse

if TYPE_CHECKING:
    from httpx import Client


class InterpretEndpoint:
    """Ask natural-language questions about decisions and records.

    Parameters
    ----------
    client:
        The shared :class:`httpx.Client` managed by :class:`SolaceSentryClient`.
    base_url:
        API base URL (e.g. ``https://solacesentry.com/api``).
    """

    _PATH_TEMPLATE = "/v1/projects/{project_id}/interpret"

    def __init__(self, client: Client, base_url: str) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")

    # -- helpers -------------------------------------------------------------

    def _url(self, project_id: str) -> str:
        path = self._PATH_TEMPLATE.format(project_id=project_id)
        return f"{self._base_url}{path}"

    def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        response = self._client.request(method, url, **kwargs)
        response.raise_for_status()
        return response.json()

    # -- public API ----------------------------------------------------------

    def explain(
        self,
        project_id: str,
        question: str,
        *,
        record_id: str | None = None,
        session_id: str | None = None,
        context: dict[str, Any] | None = None,
        context_format: str | None = None,
    ) -> InterpretResponse:
        """Ask a natural-language question about a decision or project state.

        Parameters
        ----------
        project_id:
            Target project identifier.
        question:
            The question to ask (e.g. "Why was this observation flagged?").
        record_id:
            Optional decision record to scope the question to.
        session_id:
            Optional session ID for multi-turn conversations.
        context:
            Optional additional context payload.
        context_format:
            Format hint for *context* (e.g. ``json``, ``text``).

        Returns
        -------
        InterpretResponse
            Answer with references, grounding information, and follow-up
            suggestions.
        """
        body = InterpretRequest(
            question=question,
            record_id=record_id,
            session_id=session_id,
            context_payload=context,
            context_format=context_format,
        )
        data = self._request(
            "POST",
            self._url(project_id),
            json=body.model_dump(exclude_none=True, by_alias=True),
        )
        return InterpretResponse.model_validate(data)
