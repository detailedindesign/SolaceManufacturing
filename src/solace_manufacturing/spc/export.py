"""Terminal rendering for SPC control charts.

Produces compact ASCII/Unicode charts suitable for display in a Rich-enabled
terminal.  Data points are plotted alongside horizontal control-limit lines
and violating points are highlighted with a distinct marker.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    from solace_manufacturing.spc.charts import ControlChart

# ---------------------------------------------------------------------------
# Unicode box-drawing / marker characters
# ---------------------------------------------------------------------------

_CHAR_POINT = "\u2022"  # bullet: normal data point
_CHAR_VIOLATION = "\u2716"  # heavy X: rule violation
_CHAR_HLINE = "\u2500"  # horizontal line
_CHAR_VLINE = "\u2502"  # vertical line
_CHAR_CROSS = "\u253c"  # crossing
_CHAR_CORNER_TL = "\u250c"  # top-left corner
_CHAR_CORNER_BL = "\u2514"  # bottom-left corner
_CHAR_TEE_LEFT = "\u251c"  # left tee


def render_chart_terminal(
    chart: ControlChart,
    width: int = 80,
) -> str:
    """Render a fitted control chart as a Unicode string for the terminal.

    Parameters
    ----------
    chart : ControlChart
        A fitted control chart instance (must expose ``to_dict()`` and
        ``evaluate_rules()``).
    width : int
        Total width of the rendered output in characters.

    Returns
    -------
    str
        Multi-line string ready for ``print()`` or Rich console output.
    """
    info = chart.to_dict()
    limits = chart.control_limits()

    # Determine the data series to plot
    data = _extract_series(info)
    n = len(data)

    # Gather violation indices
    violations = chart.evaluate_rules()
    violating_indices: set[int] = set()
    for v in violations:
        violating_indices.update(v.points)

    # Layout constants
    label_width = 10  # left gutter for labels
    plot_width = width - label_width - 1  # 1 for right border
    if plot_width < 10:
        plot_width = 10

    # Compute y-axis range with a little padding
    all_vals = list(data) + [limits.ucl, limits.cl, limits.lcl]
    y_min = min(all_vals)
    y_max = max(all_vals)
    y_range = y_max - y_min
    if y_range == 0:
        y_range = 1.0
    padding = y_range * 0.10
    y_min -= padding
    y_max += padding
    y_range = y_max - y_min

    # Chart height in rows
    chart_height = 21

    def y_to_row(val: float) -> int:
        """Map a y value to a row index (0 = top)."""
        frac = (val - y_min) / y_range
        row = chart_height - 1 - int(round(frac * (chart_height - 1)))
        return max(0, min(chart_height - 1, row))

    # Build the grid
    grid = [[" "] * plot_width for _ in range(chart_height)]

    # Draw horizontal limit lines
    ucl_row = y_to_row(limits.ucl)
    cl_row = y_to_row(limits.cl)
    lcl_row = y_to_row(limits.lcl)

    for col in range(plot_width):
        grid[ucl_row][col] = _CHAR_HLINE
        grid[cl_row][col] = _CHAR_HLINE
        grid[lcl_row][col] = _CHAR_HLINE

    # Plot data points (spread evenly across the plot width)
    for i, val in enumerate(data):
        col = int(round(i * (plot_width - 1) / max(n - 1, 1)))
        row = y_to_row(val)
        if i in violating_indices:
            grid[row][col] = _CHAR_VIOLATION
        else:
            grid[row][col] = _CHAR_POINT

    # Assemble output lines
    lines: list[str] = []

    # Title
    chart_type = info.get("chart_type", "Control Chart")
    title = f" {chart_type} Control Chart "
    lines.append(title.center(width))
    lines.append("")

    # Build rows with y-axis labels
    for r in range(chart_height):
        # Label on the left for limit lines
        if r == ucl_row:
            label = f"UCL {limits.ucl:7.3f}"
        elif r == cl_row:
            label = f" CL {limits.cl:7.3f}"
        elif r == lcl_row:
            label = f"LCL {limits.lcl:7.3f}"
        else:
            label = ""

        label = label.ljust(label_width)
        row_str = "".join(grid[r])
        lines.append(f"{label}{_CHAR_VLINE}{row_str}{_CHAR_VLINE}")

    # Bottom border
    lines.append(" " * label_width + _CHAR_CORNER_BL + _CHAR_HLINE * plot_width + _CHAR_CORNER_BL)

    # X-axis annotation
    x_label = f"  Samples: 1..{n}"
    lines.append(" " * label_width + x_label)

    # Summary
    lines.append("")
    n_violations = sum(len(v.points) for v in violations)
    lines.append(f"  Points: {n}  |  Violations: {n_violations}")
    if violations:
        for v in violations:
            marker = "!!" if v.severity == "violation" else " ~"
            lines.append(
                f"  {marker} {v.rule_name}: {v.rule_description} "
                f"(pts: {v.points[:8]}{'...' if len(v.points) > 8 else ''})"
            )

    lines.append("")
    return "\n".join(lines)


def _extract_series(info: dict[str, Any]) -> np.ndarray:
    """Extract the primary data series from a chart's ``to_dict()`` output."""
    for key in (
        "subgroup_means",
        "individuals",
        "proportions",
        "defectives",
        "counts",
        "rates",
    ):
        if key in info:
            return np.asarray(info[key], dtype=float)
    raise ValueError("Cannot determine data series from chart dict")
