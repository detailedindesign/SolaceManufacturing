"""Inspection module — incoming, in-process, and final inspection management."""

from solace_manufacturing.inspection.sampling import get_sampling_plan
from solace_manufacturing.inspection.service import InspectionService

__all__ = ["InspectionService", "get_sampling_plan"]
