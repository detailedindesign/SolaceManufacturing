"""Observations endpoint for the SolaceSentry SDK.

Provides operations against ``/v1/projects/{project_id}/observations``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from solace_manufacturing.sdk.models import Observation, ObservationCreate

if TYPE_CHECKING:
    from httpx import Client


class ObservationsEndpoint:
    """Ingest and query observations for a SolaceSentry project.

    Parameters
    ----------
    client:
        The shared :class:`httpx.Client` managed by :class:`SolaceSentryClient`.
    base_url:
        API base URL (e.g. ``https://solacesentry.com/api``).
    """

    _PATH_TEMPLATE = "/v1/projects/{project_id}/observations"

    def __init__(self, client: Client, base_url: str) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")

    # -- helpers -------------------------------------------------------------

    def _url(self, project_id: str, *parts: str) -> str:
        base = self._PATH_TEMPLATE.format(project_id=project_id)
        segments = [self._base_url, base, *parts]
        return "/".join(s.strip("/") for s in segments if s)

    def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        response = self._client.request(method, url, **kwargs)
        response.raise_for_status()
        return response.json()

    # -- public API ----------------------------------------------------------

    def create(
        self,
        project_id: str,
        payload: dict[str, Any],
        *,
        source_type: str,
        source_id: str,
        observation_type: str,
    ) -> Observation:
        """Submit a single observation.

        Parameters
        ----------
        project_id:
            Target project identifier.
        payload:
            Arbitrary observation data.
        source_type:
            Originating source category (e.g. ``sensor``, ``api``).
        source_id:
            Identifier of the originating source.
        observation_type:
            Classification of the observation.

        Returns
        -------
        Observation
            The persisted observation with server-assigned fields.
        """
        body = ObservationCreate(
            payload=payload,
            source_type=source_type,
            source_id=source_id,
            observation_type=observation_type,
        )
        data = self._request(
            "POST",
            self._url(project_id),
            json=body.model_dump(by_alias=True),
        )
        return Observation.model_validate(data)

    def batch(
        self,
        project_id: str,
        observations: list[ObservationCreate],
    ) -> list[Observation]:
        """Submit multiple observations in a single request.

        Parameters
        ----------
        project_id:
            Target project identifier.
        observations:
            List of observation payloads.

        Returns
        -------
        list[Observation]
            The persisted observations.
        """
        body = [obs.model_dump(by_alias=True) for obs in observations]
        data = self._request(
            "POST",
            self._url(project_id, "batch"),
            json=body,
        )
        return [Observation.model_validate(item) for item in data]

    def get(self, project_id: str, observation_id: str) -> Observation:
        """Retrieve a single observation.

        Parameters
        ----------
        project_id:
            Owning project identifier.
        observation_id:
            Unique observation identifier.

        Returns
        -------
        Observation
        """
        data = self._request("GET", self._url(project_id, observation_id))
        return Observation.model_validate(data)

    def list(
        self,
        project_id: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Observation]:
        """List observations for a project with pagination.

        Parameters
        ----------
        project_id:
            Owning project identifier.
        limit:
            Maximum number of observations to return (default 50).
        offset:
            Number of observations to skip (default 0).

        Returns
        -------
        list[Observation]
        """
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        data = self._request(
            "GET",
            self._url(project_id),
            params=params,
        )
        return [Observation.model_validate(item) for item in data]
