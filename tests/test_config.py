"""Tests for core/config.py -- Application configuration."""

from __future__ import annotations

from pathlib import Path

from solace_manufacturing.core.config import Settings, get_settings

# =====================================================================
# Default settings
# =====================================================================


class TestDefaultSettings:
    """Verify defaults when no env vars or config files are present."""

    def test_default_translation_engine(self, tmp_config):
        settings = Settings()
        assert settings.translation_engine == "huggingface"

    def test_default_translation_model(self, tmp_config):
        settings = Settings()
        assert settings.translation_model == "facebook/m2m100_418M"

    def test_default_manufacturing_vertical(self, tmp_config):
        settings = Settings()
        assert settings.manufacturing.vertical == "general"

    def test_default_manufacturing_standard(self, tmp_config):
        settings = Settings()
        assert settings.manufacturing.standard == "iso9001"

    def test_default_manufacturing_unit(self, tmp_config):
        settings = Settings()
        assert settings.manufacturing.default_unit == "mm"

    def test_default_sentry_base_url(self, tmp_config):
        settings = Settings()
        assert settings.sentry.base_url == "https://solacesentry.com/api"

    def test_default_sentry_timeout(self, tmp_config):
        settings = Settings()
        assert settings.sentry.timeout == 30.0

    def test_default_sentry_max_retries(self, tmp_config):
        settings = Settings()
        assert settings.sentry.max_retries == 3

    def test_default_sentry_api_key_empty(self, tmp_config):
        settings = Settings()
        assert settings.sentry.api_key == ""

    def test_sentry_not_configured_without_key(self, tmp_config):
        settings = Settings()
        assert settings.sentry.is_configured is False

    def test_database_url_defaults_to_sqlite(self, tmp_config):
        settings = Settings()
        assert settings.database_url.startswith("sqlite:///")


# =====================================================================
# Environment variable overrides
# =====================================================================


class TestEnvVarOverrides:
    """Verify that SOLACE_* env vars override defaults."""

    def test_override_database_url(self, tmp_config, monkeypatch):
        monkeypatch.setenv("SOLACE_DATABASE_URL", "postgresql://localhost/test")
        settings = Settings()
        assert settings.database_url == "postgresql://localhost/test"

    def test_override_translation_engine(self, tmp_config, monkeypatch):
        monkeypatch.setenv("SOLACE_TRANSLATION_ENGINE", "external")
        settings = Settings()
        assert settings.translation_engine == "external"

    def test_override_translation_model(self, tmp_config, monkeypatch):
        monkeypatch.setenv("SOLACE_TRANSLATION_MODEL", "my-custom-model")
        settings = Settings()
        assert settings.translation_model == "my-custom-model"

    def test_override_config_dir(self, monkeypatch, tmp_path):
        custom_dir = tmp_path / "custom_config"
        custom_dir.mkdir()
        monkeypatch.setenv("SOLACE_CONFIG_DIR", str(custom_dir))
        monkeypatch.setenv("SOLACE_DATA_DIR", str(tmp_path / "data"))
        settings = Settings()
        assert settings.config_dir == custom_dir

    def test_override_data_dir(self, monkeypatch, tmp_path):
        custom_dir = tmp_path / "custom_data"
        custom_dir.mkdir()
        monkeypatch.setenv("SOLACE_DATA_DIR", str(custom_dir))
        monkeypatch.setenv("SOLACE_CONFIG_DIR", str(tmp_path / "config"))
        settings = Settings()
        assert settings.data_dir == custom_dir


# =====================================================================
# Computed properties
# =====================================================================


class TestComputedProperties:
    """Verify derived / computed attributes."""

    def test_config_file_path(self, tmp_config):
        settings = Settings()
        assert settings.config_file == settings.config_dir / "config.toml"

    def test_db_path_from_sqlite_url(self, tmp_config, monkeypatch):
        monkeypatch.setenv("SOLACE_DATABASE_URL", "sqlite:///path/to/db.sqlite")
        settings = Settings()
        assert settings.db_path == Path("path/to/db.sqlite")

    def test_ensure_dirs_creates_directories(self, tmp_path, monkeypatch):
        config_dir = tmp_path / "new_config"
        data_dir = tmp_path / "new_data"
        monkeypatch.setenv("SOLACE_CONFIG_DIR", str(config_dir))
        monkeypatch.setenv("SOLACE_DATA_DIR", str(data_dir))
        monkeypatch.setenv("SOLACE_DATABASE_URL", "sqlite:///test.db")
        settings = Settings()
        settings.ensure_dirs()
        assert config_dir.exists()
        assert data_dir.exists()


# =====================================================================
# get_settings() factory
# =====================================================================


class TestGetSettings:
    """Test the get_settings() convenience function."""

    def test_returns_settings_instance(self, tmp_config):
        settings = get_settings()
        assert isinstance(settings, Settings)

    def test_get_settings_uses_defaults(self, tmp_config):
        settings = get_settings()
        assert settings.manufacturing.vertical == "general"


# =====================================================================
# SentryConfig sub-model
# =====================================================================


class TestSentryConfig:
    """Test the nested SentryConfig model."""

    def test_is_configured_with_api_key(self, tmp_config, monkeypatch):
        monkeypatch.setenv("SOLACE_SENTRY__API_KEY", "sk_test_key")
        settings = Settings()
        assert settings.sentry.api_key == "sk_test_key"
        assert settings.sentry.is_configured is True

    def test_default_project_id_empty(self, tmp_config):
        settings = Settings()
        assert settings.sentry.project_id == ""
