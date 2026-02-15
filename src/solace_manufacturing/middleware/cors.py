from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi.middleware.cors import CORSMiddleware

from solace_manufacturing.core.config import get_settings

if TYPE_CHECKING:
    from fastapi import FastAPI


def configure_cors(app: FastAPI) -> None:
    """Apply CORS middleware based on application settings."""
    settings = get_settings()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
