"""Projects endpoint for the SolaceSentry SDK.

Provides CRUD operations against ``/v1/projects``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from solace_manufacturing.sdk.models import Project, ProjectCreate

if TYPE_CHECKING:
    from httpx import Client


class ProjectsEndpoint:
    """Interact with SolaceSentry projects.

    Parameters
    ----------
    client:
        The shared :class:`httpx.Client` managed by :class:`SolaceSentryClient`.
    base_url:
        API base URL (e.g. ``https://solacesentry.com/api``).
    """

    _PATH = "/v1/projects"

    def __init__(self, client: Client, base_url: str) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")

    # -- helpers -------------------------------------------------------------

    def _url(self, *parts: str) -> str:
        segments = [self._base_url, self._PATH, *parts]
        return "/".join(s.strip("/") for s in segments if s)

    def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        """Delegate to the shared httpx client.

        The actual retry / error-handling logic lives in
        :meth:`SolaceSentryClient._request`; this is a thin pass-through so
        endpoint methods stay concise.
        """
        response = self._client.request(method, url, **kwargs)
        response.raise_for_status()
        return response.json()

    # -- public API ----------------------------------------------------------

    def create(
        self,
        name: str,
        domain: str,
        risk_tier: str,
        *,
        strictness: str | None = None,
        logging_level: str | None = None,
    ) -> Project:
        """Create a new project.

        Parameters
        ----------
        name:
            Human-readable project name.
        domain:
            Domain classification (e.g. ``manufacturing``, ``pharma``).
        risk_tier:
            Risk tier identifier (e.g. ``high``, ``medium``, ``low``).
        strictness:
            Optional strictness level override.
        logging_level:
            Optional logging verbosity.

        Returns
        -------
        Project
            The newly created project.
        """
        body = ProjectCreate(
            name=name,
            domain=domain,
            risk_tier=risk_tier,
            strictness=strictness,
            logging_level=logging_level,
        )
        data = self._request(
            "POST",
            self._url(),
            json=body.model_dump(exclude_none=True, by_alias=True),
        )
        return Project.model_validate(data)

    def get(self, project_id: str) -> Project:
        """Retrieve a single project by ID.

        Parameters
        ----------
        project_id:
            Unique project identifier.

        Returns
        -------
        Project
        """
        data = self._request("GET", self._url(project_id))
        return Project.model_validate(data)

    def list(self) -> list[Project]:
        """List all projects accessible with the current API key.

        Returns
        -------
        list[Project]
        """
        data = self._request("GET", self._url())
        return [Project.model_validate(item) for item in data]
