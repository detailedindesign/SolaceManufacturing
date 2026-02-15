"""Expectations endpoint for the SolaceSentry SDK.

Provides operations against ``/v1/projects/{project_id}/expectations``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from solace_manufacturing.sdk.models import Expectation, ExpectationCreate

if TYPE_CHECKING:
    from httpx import Client


class ExpectationsEndpoint:
    """Manage quality and compliance expectations for a project.

    Parameters
    ----------
    client:
        The shared :class:`httpx.Client` managed by :class:`SolaceSentryClient`.
    base_url:
        API base URL (e.g. ``https://solacesentry.com/api``).
    """

    _PATH_TEMPLATE = "/v1/projects/{project_id}/expectations"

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
        name: str,
        severity: str,
        *,
        evaluator_type: str,
        evaluator_ref: str,
        parameters: dict[str, Any] | None = None,
        protection_level: str = "standard",
        observation_types: list[str] | None = None,
        domains: list[str] | None = None,
    ) -> Expectation:
        """Create a new expectation on a project.

        Parameters
        ----------
        project_id:
            Target project identifier.
        name:
            Human-readable expectation name.
        severity:
            Severity level (e.g. ``critical``, ``high``, ``medium``, ``low``).
        evaluator_type:
            Type of evaluator to run (e.g. ``threshold``, ``regex``, ``ml``).
        evaluator_ref:
            Reference key for the evaluator implementation.
        parameters:
            Evaluator-specific configuration parameters.
        protection_level:
            Protection level (e.g. ``standard``, ``elevated``, ``maximum``).
        observation_types:
            Observation types this expectation applies to.
        domains:
            Domains this expectation is scoped to.

        Returns
        -------
        Expectation
            The newly created expectation.
        """
        body = ExpectationCreate(
            name=name,
            severity=severity,
            evaluator_type=evaluator_type,
            evaluator_ref=evaluator_ref,
            parameters=parameters or {},
            protection_level=protection_level,
            observation_types=observation_types or [],
            domains=domains or [],
        )
        data = self._request(
            "POST",
            self._url(project_id),
            json=body.model_dump(by_alias=True),
        )
        return Expectation.model_validate(data)

    def get(self, project_id: str, expectation_id: str) -> Expectation:
        """Retrieve a single expectation.

        Parameters
        ----------
        project_id:
            Owning project identifier.
        expectation_id:
            Unique expectation identifier.

        Returns
        -------
        Expectation
        """
        data = self._request("GET", self._url(project_id, expectation_id))
        return Expectation.model_validate(data)

    def list(
        self,
        project_id: str,
        *,
        active_only: bool = False,
    ) -> list[Expectation]:
        """List expectations for a project.

        Parameters
        ----------
        project_id:
            Owning project identifier.
        active_only:
            When ``True``, only return enabled expectations.

        Returns
        -------
        list[Expectation]
        """
        params: dict[str, Any] = {}
        if active_only:
            params["enabled"] = "true"
        data = self._request(
            "GET",
            self._url(project_id),
            params=params,
        )
        return [Expectation.model_validate(item) for item in data]

    def enable(
        self,
        project_id: str,
        expectation_id: str,
        *,
        enabled: bool = True,
    ) -> Expectation:
        """Enable or disable an expectation.

        Parameters
        ----------
        project_id:
            Owning project identifier.
        expectation_id:
            Unique expectation identifier.
        enabled:
            ``True`` to enable, ``False`` to disable.

        Returns
        -------
        Expectation
            The updated expectation.
        """
        data = self._request(
            "PATCH",
            self._url(project_id, expectation_id),
            json={"enabled": enabled},
        )
        return Expectation.model_validate(data)
