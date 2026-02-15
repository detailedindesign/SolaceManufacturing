"""Records endpoint for the SolaceSentry SDK.

Provides operations against ``/v1/projects/{project_id}/records``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from solace_manufacturing.sdk.models import DecisionRecord

if TYPE_CHECKING:
    from httpx import Client


class RecordsEndpoint:
    """Query persisted decision records for a project.

    Parameters
    ----------
    client:
        The shared :class:`httpx.Client` managed by :class:`SolaceSentryClient`.
    base_url:
        API base URL (e.g. ``https://solacesentry.com/api``).
    """

    _PATH_TEMPLATE = "/v1/projects/{project_id}/records"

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

    def get(self, project_id: str, record_id: str) -> DecisionRecord:
        """Retrieve a single decision record.

        Parameters
        ----------
        project_id:
            Owning project identifier.
        record_id:
            Unique record identifier.

        Returns
        -------
        DecisionRecord
        """
        data = self._request("GET", self._url(project_id, record_id))
        return DecisionRecord.model_validate(data)

    def list(
        self,
        project_id: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[DecisionRecord]:
        """List decision records for a project with pagination.

        Parameters
        ----------
        project_id:
            Owning project identifier.
        limit:
            Maximum number of records to return (default 50).
        offset:
            Number of records to skip (default 0).

        Returns
        -------
        list[DecisionRecord]
        """
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        data = self._request(
            "GET",
            self._url(project_id),
            params=params,
        )
        return [DecisionRecord.model_validate(item) for item in data]
