"""SPC module — statistical process control charts, rules, and capability."""

from solace_manufacturing.spc.capability import calculate_capability
from solace_manufacturing.spc.charts import IMRChart, XBarRChart

__all__ = ["XBarRChart", "IMRChart", "calculate_capability"]
