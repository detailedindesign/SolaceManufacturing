"""Application configuration using pydantic-settings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from platformdirs import user_config_dir, user_data_dir
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_config_dir() -> Path:
    return Path(user_config_dir("solace-manufacturing", "SolaceSentry"))


def _default_data_dir() -> Path:
    return Path(user_data_dir("solace-manufacturing", "SolaceSentry"))


class SentryConfig(BaseSettings):
    """SolaceSentry API connection settings."""

    api_key: str = ""
    base_url: str = "https://solacesentry.com/api"
    timeout: float = 30.0
    max_retries: int = 3
    project_id: str = ""

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)


class ManufacturingConfig(BaseSettings):
    """Manufacturing vertical configuration."""

    vertical: str = "general"  # general, cnc, automotive, aerospace, electronics, food, plastics
    standard: str = "iso9001"  # iso9001, as9100, iatf16949
    default_unit: str = "mm"
    company_name: str = ""
    default_inspector: str = ""


class Settings(BaseSettings):
    """Root application settings."""

    model_config = SettingsConfigDict(
        env_prefix="SOLACE_",
        env_nested_delimiter="__",
        toml_file="config.toml",
    )

    config_dir: Path = Field(default_factory=_default_config_dir)
    data_dir: Path = Field(default_factory=_default_data_dir)
    database_url: str = ""
    sentry: SentryConfig = Field(default_factory=SentryConfig)
    manufacturing: ManufacturingConfig = Field(default_factory=ManufacturingConfig)
    translation_engine: str = "huggingface"  # huggingface, sentry, external
    translation_model: str = "facebook/m2m100_418M"
    secret_key: str = "change-me-in-production"
    auth_enabled: bool = False
    token_expiry_minutes: int = 480
    log_format: str = "text"  # text or json
    log_level: str = "INFO"
    metrics_enabled: bool = False
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])
    rate_limit_per_minute: int = 60
    trusted_hosts: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _set_defaults(self) -> Settings:
        if not self.database_url:
            db_path = self.data_dir / "solace.db"
            self.database_url = f"sqlite:///{db_path}"
        return self

    @property
    def config_file(self) -> Path:
        return self.config_dir / "config.toml"

    @property
    def db_path(self) -> Path:
        url = self.database_url
        if url.startswith("sqlite:///"):
            return Path(url.replace("sqlite:///", ""))
        return self.data_dir / "solace.db"

    def ensure_dirs(self) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def save(self) -> None:
        self.ensure_dirs()
        import tomli_w  # noqa: F811 — only needed for save

        data: dict[str, Any] = {
            "database_url": self.database_url,
            "translation_engine": self.translation_engine,
            "translation_model": self.translation_model,
            "sentry": {
                "api_key": self.sentry.api_key,
                "base_url": self.sentry.base_url,
                "project_id": self.sentry.project_id,
            },
            "manufacturing": {
                "vertical": self.manufacturing.vertical,
                "standard": self.manufacturing.standard,
                "default_unit": self.manufacturing.default_unit,
                "company_name": self.manufacturing.company_name,
                "default_inspector": self.manufacturing.default_inspector,
            },
        }
        self.config_file.write_bytes(tomli_w.dumps(data).encode())

    @classmethod
    def load(cls) -> Settings:
        config_dir = _default_config_dir()
        config_file = config_dir / "config.toml"
        if config_file.exists():
            try:
                import tomllib
            except ImportError:
                import tomli as tomllib
            data = tomllib.loads(config_file.read_text())
            return cls(**data)
        return cls()


def get_settings() -> Settings:
    return Settings.load()
