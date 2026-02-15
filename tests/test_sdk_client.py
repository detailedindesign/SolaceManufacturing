"""Tests for sdk/client.py -- SolaceSentry API client."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest

from solace_manufacturing.sdk.client import SolaceSentryClient

# A valid API key matching the sk_{env}_{random20+} pattern.
_TEST_API_KEY = "sk_test_abcdefghij1234567890"


# =====================================================================
# Client initialization
# =====================================================================


class TestClientInitialization:
    """Verify SolaceSentryClient constructor behavior."""

    def test_init_with_explicit_api_key(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY, validate_key=True)
        assert client._api_key == _TEST_API_KEY
        client.close()

    def test_init_sets_default_base_url(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        assert client._base_url == "https://solacesentry.com/api"
        client.close()

    def test_init_custom_base_url(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY, base_url="https://custom.api.com/v2/")
        # Trailing slash should be stripped.
        assert client._base_url == "https://custom.api.com/v2"
        client.close()

    def test_init_custom_timeout(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY, timeout=60.0)
        assert client._timeout == 60.0
        client.close()

    def test_init_custom_max_retries(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY, max_retries=5)
        assert client._max_retries == 5
        client.close()

    def test_init_default_timeout(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        assert client._timeout == 30.0
        client.close()

    def test_init_default_max_retries(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        assert client._max_retries == 3
        client.close()


# =====================================================================
# API key handling
# =====================================================================


class TestAPIKeyHandling:
    """Test API key resolution and validation."""

    def test_key_from_env_var(self, monkeypatch):
        monkeypatch.setenv("SOLACE_SENTRY_API_KEY", _TEST_API_KEY)
        client = SolaceSentryClient()
        assert client._api_key == _TEST_API_KEY
        client.close()

    def test_missing_key_raises(self, monkeypatch):
        monkeypatch.delenv("SOLACE_SENTRY_API_KEY", raising=False)
        with pytest.raises(RuntimeError, match="API key not found"):
            SolaceSentryClient()

    def test_invalid_key_format_raises(self):
        with pytest.raises(ValueError, match="Invalid SolaceSentry API key"):
            SolaceSentryClient(api_key="bad-key", validate_key=True)

    def test_validation_skipped_when_disabled(self):
        # Should not raise even with a non-standard key format.
        client = SolaceSentryClient(api_key="any-key-format", validate_key=False)
        assert client._api_key == "any-key-format"
        client.close()

    def test_key_from_credentials_file(self, monkeypatch, tmp_path):
        monkeypatch.delenv("SOLACE_SENTRY_API_KEY", raising=False)
        creds_file = tmp_path / "credentials"
        creds_file.write_text(_TEST_API_KEY, encoding="utf-8")

        with patch("solace_manufacturing.sdk.auth._CONFIG_CANDIDATES", [creds_file]):
            client = SolaceSentryClient()
            assert client._api_key == _TEST_API_KEY
            client.close()

    def test_key_from_credentials_file_with_equals_format(self, monkeypatch, tmp_path):
        monkeypatch.delenv("SOLACE_SENTRY_API_KEY", raising=False)
        creds_file = tmp_path / "credentials"
        creds_file.write_text(f"api_key = {_TEST_API_KEY}\n", encoding="utf-8")

        with patch("solace_manufacturing.sdk.auth._CONFIG_CANDIDATES", [creds_file]):
            client = SolaceSentryClient()
            assert client._api_key == _TEST_API_KEY
            client.close()


# =====================================================================
# HTTP client setup
# =====================================================================


class TestHTTPClient:
    """Verify the underlying HTTP client configuration."""

    def test_http_client_is_httpx(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        assert isinstance(client.http_client, httpx.Client)
        client.close()

    def test_authorization_header_set(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        auth_header = client.http_client.headers.get("authorization")
        assert auth_header == f"Bearer {_TEST_API_KEY}"
        client.close()

    def test_user_agent_header_set(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        ua = client.http_client.headers.get("user-agent")
        assert "SolaceSentry" in ua
        client.close()

    def test_content_type_json(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        ct = client.http_client.headers.get("content-type")
        assert ct == "application/json"
        client.close()


# =====================================================================
# Context manager
# =====================================================================


class TestContextManager:
    """Test context manager (with-statement) support."""

    def test_context_manager_returns_client(self):
        with SolaceSentryClient(api_key=_TEST_API_KEY) as client:
            assert isinstance(client, SolaceSentryClient)

    def test_context_manager_closes_on_exit(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        with client:
            pass
        # After exiting, the httpx client should be closed.
        # Accessing a closed client will raise on next request.
        # We verify by checking the internal state.
        assert client._http_client.is_closed


# =====================================================================
# Endpoint accessors
# =====================================================================


class TestEndpointAccessors:
    """Verify lazy endpoint property creation."""

    def test_projects_endpoint(self):
        with SolaceSentryClient(api_key=_TEST_API_KEY) as client:
            projects = client.projects
            assert projects is not None

    def test_observations_endpoint(self):
        with SolaceSentryClient(api_key=_TEST_API_KEY) as client:
            observations = client.observations
            assert observations is not None

    def test_expectations_endpoint(self):
        with SolaceSentryClient(api_key=_TEST_API_KEY) as client:
            expectations = client.expectations
            assert expectations is not None

    def test_inference_endpoint(self):
        with SolaceSentryClient(api_key=_TEST_API_KEY) as client:
            inference = client.inference
            assert inference is not None

    def test_records_endpoint(self):
        with SolaceSentryClient(api_key=_TEST_API_KEY) as client:
            records = client.records
            assert records is not None

    def test_interpret_endpoint(self):
        with SolaceSentryClient(api_key=_TEST_API_KEY) as client:
            interpret = client.interpret
            assert interpret is not None

    def test_endpoints_are_cached(self):
        with SolaceSentryClient(api_key=_TEST_API_KEY) as client:
            p1 = client.projects
            p2 = client.projects
            assert p1 is p2


# =====================================================================
# Mock HTTP requests
# =====================================================================


class TestMockHTTPRequests:
    """Test _request method with mocked HTTP transport."""

    def test_successful_get_request(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)

        mock_response = MagicMock(spec=httpx.Response)
        mock_response.is_success = True
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": [{"id": "1", "name": "Project A"}]}
        mock_response.headers = {}

        with patch.object(client._http_client, "request", return_value=mock_response):
            result = client._request("GET", "/v1/projects")
            assert result == {"data": [{"id": "1", "name": "Project A"}]}

        client.close()

    def test_204_returns_none(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)

        mock_response = MagicMock(spec=httpx.Response)
        mock_response.is_success = True
        mock_response.status_code = 204
        mock_response.headers = {}

        with patch.object(client._http_client, "request", return_value=mock_response):
            result = client._request("DELETE", "/v1/projects/123")
            assert result is None

        client.close()

    def test_401_raises_auth_error(self):
        from solace_manufacturing.sdk.exceptions import SentryAuthError

        client = SolaceSentryClient(api_key=_TEST_API_KEY)

        mock_response = MagicMock(spec=httpx.Response)
        mock_response.is_success = False
        mock_response.status_code = 401
        mock_response.reason_phrase = "Unauthorized"
        mock_response.json.return_value = {"detail": "Invalid API key"}
        mock_response.headers = {}

        with (
            patch.object(
                client._http_client,
                "request",
                return_value=mock_response,
            ),
            pytest.raises(SentryAuthError),
        ):
            client._request("GET", "/v1/projects")

        client.close()

    def test_404_raises_not_found_error(self):
        from solace_manufacturing.sdk.exceptions import SentryNotFoundError

        client = SolaceSentryClient(api_key=_TEST_API_KEY)

        mock_response = MagicMock(spec=httpx.Response)
        mock_response.is_success = False
        mock_response.status_code = 404
        mock_response.reason_phrase = "Not Found"
        mock_response.json.return_value = {"detail": "Project not found"}
        mock_response.headers = {}

        with (
            patch.object(
                client._http_client,
                "request",
                return_value=mock_response,
            ),
            pytest.raises(SentryNotFoundError),
        ):
            client._request("GET", "/v1/projects/nonexistent")

        client.close()

    def test_422_raises_validation_error(self):
        from solace_manufacturing.sdk.exceptions import SentryValidationError

        client = SolaceSentryClient(api_key=_TEST_API_KEY)

        mock_response = MagicMock(spec=httpx.Response)
        mock_response.is_success = False
        mock_response.status_code = 422
        mock_response.reason_phrase = "Unprocessable Entity"
        mock_response.json.return_value = {"detail": "Validation failed"}
        mock_response.headers = {}

        with (
            patch.object(
                client._http_client,
                "request",
                return_value=mock_response,
            ),
            pytest.raises(SentryValidationError),
        ):
            client._request("POST", "/v1/observations", json={"bad": "data"})

        client.close()


# =====================================================================
# Repr
# =====================================================================


class TestRepr:
    """Test the string representation of the client."""

    def test_repr_masks_api_key(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        r = repr(client)
        # Full key should not appear in repr.
        assert _TEST_API_KEY not in r
        # Should contain "SolaceSentryClient".
        assert "SolaceSentryClient" in r
        client.close()

    def test_repr_shows_base_url(self):
        client = SolaceSentryClient(api_key=_TEST_API_KEY)
        r = repr(client)
        assert "solacesentry.com" in r
        client.close()
