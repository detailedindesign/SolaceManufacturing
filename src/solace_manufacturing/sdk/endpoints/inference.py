"""Inference endpoint for the SolaceSentry SDK.

Provides operations against ``/v1/projects/{project_id}/infer``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from solace_manufacturing.sdk.models import InferRequest, InferResponse

if TYPE_CHECKING:
    from httpx import Client


class InferenceEndpoint:
    """Run inference (evaluation + tribunal) on a set of observations.

    Parameters
    ----------
    client:
        The shared :class:`httpx.Client` managed by :class:`SolaceSentryClient`.
    base_url:
        API base URL (e.g. ``https://solacesentry.com/api``).
    """

    _PATH_TEMPLATE = "/v1/projects/{project_id}/infer"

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

    def run(
        self,
        project_id: str,
        observation_ids: list[str],
        *,
        risk_tier_override: str | None = None,
        courtroom_mode: str | None = None,
    ) -> InferResponse:
        """Execute an inference run against the given observations.

        The server evaluates all active expectations for the project against
        the supplied observations, runs the tribunal adjudication step, and
        returns a full decision record.

        Parameters
        ----------
        project_id:
            Target project identifier.
        observation_ids:
            One or more observation IDs to evaluate.
        risk_tier_override:
            Optional override for the project's default risk tier during
            this inference run.
        courtroom_mode:
            Optional courtroom mode override (e.g. ``standard``, ``strict``).

        Returns
        -------
        InferResponse
            Complete inference result including violations, tribunal outcome,
            evidence weights, and narrative.
        """
        body = InferRequest(
            observation_ids=observation_ids,
            risk_tier_override=risk_tier_override,
            courtroom_mode=courtroom_mode,
        )
        data = self._request(
            "POST",
            self._url(project_id),
            json=body.model_dump(exclude_none=True, by_alias=True),
        )
        return InferResponse.model_validate(data)
