"""Process capability analysis (Cp, Cpk, Pp, Ppk).

Computes both short-term (within-subgroup) and long-term (overall) capability
indices using standard SPC methodology.

* **sigma_within** is estimated from R-bar / d2 when subgrouped data is
  available, or from MR-bar / d2 for individual measurements.
* **sigma_overall** is the ordinary standard deviation of *all* individual
  values.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from solace_manufacturing.core.schemas import CapabilityResult
from solace_manufacturing.spc.charts import SPC_CONSTANTS

if TYPE_CHECKING:
    from numpy.typing import ArrayLike


def _d2(n: int) -> float:
    """Return the d2 constant for subgroup size *n*."""
    if n in SPC_CONSTANTS:
        return SPC_CONSTANTS[n]["d2"]
    raise ValueError(f"No d2 constant for subgroup size {n} (valid: {sorted(SPC_CONSTANTS)})")


def calculate_capability(
    data: ArrayLike,
    usl: float,
    lsl: float,
    subgroup_size: int | None = None,
) -> CapabilityResult:
    """Compute process capability indices.

    Parameters
    ----------
    data : array-like
        Measurement data.  Can be 1-D (individual observations) or 2-D
        (n_subgroups x subgroup_size).
    usl : float
        Upper specification limit.
    lsl : float
        Lower specification limit.
    subgroup_size : int | None
        If *data* is 1-D and comes from rational subgroups, pass the
        subgroup size so that sigma_within can be estimated from R-bar/d2.
        When *None*, the function infers the subgroup size from the 2-D
        shape or defaults to individual measurements (moving-range method).

    Returns
    -------
    CapabilityResult
    """
    arr = np.asarray(data, dtype=float)

    if usl <= lsl:
        raise ValueError("USL must be greater than LSL")

    if subgroup_size is not None and subgroup_size <= 0:
        raise ValueError("subgroup_size must be a positive integer")

    # ------------------------------------------------------------------
    # Reshape / determine subgroup structure
    # ------------------------------------------------------------------
    if arr.ndim == 2:
        n_subgroups, n = arr.shape
        if subgroup_size is not None and subgroup_size != n:
            raise ValueError(
                f"subgroup_size={subgroup_size} conflicts with data shape (columns={n})"
            )
        subgroup_size = n
        all_values = arr.ravel()
    elif arr.ndim == 1:
        all_values = arr
        if subgroup_size is not None and subgroup_size > 1:
            if len(all_values) % subgroup_size != 0:
                raise ValueError(
                    f"Data length {len(all_values)} is not evenly divisible "
                    f"by subgroup_size={subgroup_size}"
                )
            arr = all_values.reshape(-1, subgroup_size)
            n_subgroups, n = arr.shape
        else:
            subgroup_size = 1
            arr = all_values
    else:
        raise ValueError("Data must be 1-D or 2-D")

    if len(all_values) < 2:
        raise ValueError("Need at least 2 observations")

    mean = float(all_values.mean())

    # ------------------------------------------------------------------
    # Sigma within (short-term)
    # ------------------------------------------------------------------
    if subgroup_size >= 2:
        # Use R-bar / d2 for subgroup sizes 2-10
        d2_val = _d2(subgroup_size)
        subgroup_ranges = arr.max(axis=1) - arr.min(axis=1)
        r_bar = float(subgroup_ranges.mean())
        sigma_within = r_bar / d2_val
    else:
        # Individual measurements: use MR-bar / d2 (span = 2)
        d2_val = _d2(2)
        moving_ranges = np.abs(np.diff(all_values))
        mr_bar = float(moving_ranges.mean())
        sigma_within = mr_bar / d2_val

    # Guard against zero sigma (all identical values)
    if sigma_within == 0:
        sigma_within = 1e-10

    # ------------------------------------------------------------------
    # Sigma overall (long-term)
    # ------------------------------------------------------------------
    sigma_overall = float(all_values.std(ddof=1))
    if sigma_overall == 0:
        sigma_overall = 1e-10

    # ------------------------------------------------------------------
    # Capability indices
    # ------------------------------------------------------------------
    cp = (usl - lsl) / (6 * sigma_within)
    cpu = (usl - mean) / (3 * sigma_within)
    cpl = (mean - lsl) / (3 * sigma_within)
    cpk = min(cpu, cpl)

    pp = (usl - lsl) / (6 * sigma_overall)
    ppu = (usl - mean) / (3 * sigma_overall)
    ppl = (mean - lsl) / (3 * sigma_overall)
    ppk = min(ppu, ppl)

    # ------------------------------------------------------------------
    # Assessment
    # ------------------------------------------------------------------
    if cpk >= 1.33:
        assessment = "capable"
    elif cpk >= 1.0:
        assessment = "marginal"
    else:
        assessment = "not_capable"

    return CapabilityResult(
        cp=round(cp, 4),
        cpk=round(cpk, 4),
        pp=round(pp, 4),
        ppk=round(ppk, 4),
        usl=usl,
        lsl=lsl,
        mean=round(mean, 6),
        std_within=round(sigma_within, 6),
        std_overall=round(sigma_overall, 6),
        assessment=assessment,
    )
