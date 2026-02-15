"""Master router that includes all v1 sub-routers."""

from __future__ import annotations

from fastapi import APIRouter

from .compliance import router as compliance_router
from .inspections import router as inspections_router
from .spc import router as spc_router
from .suppliers import router as suppliers_router
from .traceability import router as traceability_router
from .translations import router as translations_router

api_v1_router = APIRouter(prefix="/api/v1", tags=["v1"])
api_v1_router.include_router(inspections_router)
api_v1_router.include_router(spc_router)
api_v1_router.include_router(suppliers_router)
api_v1_router.include_router(compliance_router)
api_v1_router.include_router(traceability_router)
api_v1_router.include_router(translations_router)
