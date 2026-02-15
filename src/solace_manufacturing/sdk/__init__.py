"""SolaceSentry Python SDK.

Provides a high-level client for interacting with the SolaceSentry REST API
for manufacturing quality, compliance, and decision-audit workflows.

Quick start::

    from solace_manufacturing.sdk import SolaceSentryClient

    client = SolaceSentryClient(api_key="sk_prod_...")
    projects = client.projects.list()
"""

from solace_manufacturing.sdk.client import SolaceSentryClient
from solace_manufacturing.sdk.exceptions import (
    SentryAuthError,
    SentryError,
    SentryNotFoundError,
    SentryRateLimitError,
    SentryServerError,
    SentryValidationError,
)

__all__ = [
    "SolaceSentryClient",
    "SentryAuthError",
    "SentryError",
    "SentryNotFoundError",
    "SentryRateLimitError",
    "SentryServerError",
    "SentryValidationError",
]
