"""Control chart implementations for Statistical Process Control.

Provides X-bar/R, X-bar/S, IMR (individuals/moving-range), and attribute
charts (P, NP, C, U).  All charts share a common protocol so that callers
can treat them interchangeably.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

import numpy as np

from solace_manufacturing.core.schemas import ControlLimits, RuleViolation

if TYPE_CHECKING:
    from numpy.typing import ArrayLike

# ---------------------------------------------------------------------------
# SPC constants table  (subgroup sizes n = 2 .. 10)
# ---------------------------------------------------------------------------

SPC_CONSTANTS: dict[int, dict[str, float]] = {
    # fmt: off
    2: {
        "A2": 1.880,
        "A3": 2.659,
        "D3": 0.000,
        "D4": 3.267,
        "B3": 0.000,
        "B4": 3.267,
        "d2": 1.128,
        "c4": 0.7979,
    },
    3: {
        "A2": 1.023,
        "A3": 1.954,
        "D3": 0.000,
        "D4": 2.575,
        "B3": 0.000,
        "B4": 2.568,
        "d2": 1.693,
        "c4": 0.8862,
    },
    4: {
        "A2": 0.729,
        "A3": 1.628,
        "D3": 0.000,
        "D4": 2.282,
        "B3": 0.000,
        "B4": 2.266,
        "d2": 2.059,
        "c4": 0.9213,
    },
    5: {
        "A2": 0.577,
        "A3": 1.427,
        "D3": 0.000,
        "D4": 2.115,
        "B3": 0.000,
        "B4": 2.089,
        "d2": 2.326,
        "c4": 0.9400,
    },
    6: {
        "A2": 0.483,
        "A3": 1.287,
        "D3": 0.000,
        "D4": 2.004,
        "B3": 0.030,
        "B4": 1.970,
        "d2": 2.534,
        "c4": 0.9515,
    },
    7: {
        "A2": 0.419,
        "A3": 1.182,
        "D3": 0.076,
        "D4": 1.924,
        "B3": 0.118,
        "B4": 1.882,
        "d2": 2.704,
        "c4": 0.9594,
    },
    8: {
        "A2": 0.373,
        "A3": 1.099,
        "D3": 0.136,
        "D4": 1.864,
        "B3": 0.185,
        "B4": 1.815,
        "d2": 2.847,
        "c4": 0.9650,
    },
    9: {
        "A2": 0.337,
        "A3": 1.032,
        "D3": 0.184,
        "D4": 1.816,
        "B3": 0.239,
        "B4": 1.761,
        "d2": 2.970,
        "c4": 0.9693,
    },
    10: {
        "A2": 0.308,
        "A3": 0.975,
        "D3": 0.223,
        "D4": 1.777,
        "B3": 0.284,
        "B4": 1.716,
        "d2": 3.078,
        "c4": 0.9727,
    },
    # fmt: on
}


def _get_constants(n: int) -> dict[str, float]:
    """Return the SPC constants row for subgroup size *n*."""
    if n not in SPC_CONSTANTS:
        raise ValueError(
            f"Subgroup size {n} is not in the SPC constants table (valid: {sorted(SPC_CONSTANTS)})"
        )
    return SPC_CONSTANTS[n]


# ---------------------------------------------------------------------------
# Protocol
# ---------------------------------------------------------------------------


@runtime_checkable
class ControlChart(Protocol):
    """Common interface that every control chart must satisfy."""

    def fit(self, data: ArrayLike) -> ControlChart:
        """Fit the chart to observed data and compute control limits."""
        ...

    def control_limits(self) -> ControlLimits:
        """Return the computed control limits."""
        ...

    def evaluate_rules(self, rules: str | None = None) -> list[RuleViolation]:
        """Evaluate control-chart rules against the fitted data.

        Parameters
        ----------
        rules : str | None
            ``"western_electric"`` or ``"nelson"``.  Defaults to
            ``"western_electric"`` when *None*.
        """
        ...

    def to_dict(self) -> dict[str, Any]:
        """Serialize chart state to a plain dictionary."""
        ...


# ---------------------------------------------------------------------------
# Helper: lazy import of rules module (avoids circular imports)
# ---------------------------------------------------------------------------


def _run_rules(
    data: np.ndarray,
    cl: float,
    ucl: float,
    lcl: float,
    rules: str | None,
) -> list[RuleViolation]:
    from solace_manufacturing.spc.rules import (
        evaluate_nelson,
        evaluate_western_electric,
    )

    ruleset = (rules or "western_electric").lower().replace(" ", "_")
    if ruleset == "western_electric":
        return evaluate_western_electric(data, cl, ucl, lcl)
    if ruleset == "nelson":
        return evaluate_nelson(data, cl, ucl, lcl)
    raise ValueError(f"Unknown rule set: {ruleset!r}")


# ===================================================================
# Variable control charts
# ===================================================================


class XBarRChart:
    """X-bar and R chart for subgrouped variable data (subgroup size 2-10)."""

    def __init__(self) -> None:
        self._fitted = False
        self._data: np.ndarray | None = None
        self._subgroup_means: np.ndarray | None = None
        self._subgroup_ranges: np.ndarray | None = None
        self._x_bar_bar: float = 0.0
        self._r_bar: float = 0.0
        self._n: int = 0
        self._limits: ControlLimits | None = None

    # -- protocol ---------------------------------------------------------

    def fit(self, data: ArrayLike) -> XBarRChart:
        arr = np.asarray(data, dtype=float)
        if arr.ndim != 2:
            raise ValueError("XBarRChart requires a 2-D array (n_subgroups, subgroup_size)")
        n_subgroups, n = arr.shape
        if n < 2 or n > 10:
            raise ValueError(f"Subgroup size must be 2-10 for X-bar/R chart, got {n}")
        if n_subgroups < 2:
            raise ValueError("Need at least 2 subgroups")

        consts = _get_constants(n)
        self._data = arr
        self._n = n
        self._subgroup_means = arr.mean(axis=1)
        self._subgroup_ranges = arr.max(axis=1) - arr.min(axis=1)
        self._x_bar_bar = float(self._subgroup_means.mean())
        self._r_bar = float(self._subgroup_ranges.mean())

        A2 = consts["A2"]
        D3 = consts["D3"]
        D4 = consts["D4"]

        self._limits = ControlLimits(
            ucl=self._x_bar_bar + A2 * self._r_bar,
            cl=self._x_bar_bar,
            lcl=self._x_bar_bar - A2 * self._r_bar,
            ucl_r=D4 * self._r_bar,
            cl_r=self._r_bar,
            lcl_r=D3 * self._r_bar,
        )
        self._fitted = True
        return self

    def control_limits(self) -> ControlLimits:
        self._check_fitted()
        assert self._limits is not None
        return self._limits

    def evaluate_rules(self, rules: str | None = None) -> list[RuleViolation]:
        self._check_fitted()
        assert self._limits is not None and self._subgroup_means is not None
        return _run_rules(
            self._subgroup_means,
            self._limits.cl,
            self._limits.ucl,
            self._limits.lcl,
            rules,
        )

    def to_dict(self) -> dict[str, Any]:
        self._check_fitted()
        assert (
            self._limits is not None
            and self._subgroup_means is not None
            and self._subgroup_ranges is not None
        )
        return {
            "chart_type": "XBarR",
            "subgroup_size": self._n,
            "n_subgroups": len(self._subgroup_means),
            "x_bar_bar": self._x_bar_bar,
            "r_bar": self._r_bar,
            "subgroup_means": self._subgroup_means.tolist(),
            "subgroup_ranges": self._subgroup_ranges.tolist(),
            "control_limits": self._limits.model_dump(),
        }

    # -- internals --------------------------------------------------------

    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("Call .fit(data) before using the chart")

    # -- convenience accessors --------------------------------------------

    @property
    def subgroup_means(self) -> np.ndarray:
        self._check_fitted()
        assert self._subgroup_means is not None
        return self._subgroup_means

    @property
    def subgroup_ranges(self) -> np.ndarray:
        self._check_fitted()
        assert self._subgroup_ranges is not None
        return self._subgroup_ranges


class XBarSChart:
    """X-bar and S chart for subgrouped variable data (subgroup size > 10)."""

    def __init__(self) -> None:
        self._fitted = False
        self._data: np.ndarray | None = None
        self._subgroup_means: np.ndarray | None = None
        self._subgroup_stds: np.ndarray | None = None
        self._x_bar_bar: float = 0.0
        self._s_bar: float = 0.0
        self._n: int = 0
        self._limits: ControlLimits | None = None

    def fit(self, data: ArrayLike) -> XBarSChart:
        arr = np.asarray(data, dtype=float)
        if arr.ndim != 2:
            raise ValueError("XBarSChart requires a 2-D array (n_subgroups, subgroup_size)")
        n_subgroups, n = arr.shape
        if n < 2:
            raise ValueError(f"Subgroup size must be >= 2, got {n}")
        if n_subgroups < 2:
            raise ValueError("Need at least 2 subgroups")

        # For subgroup sizes within the constants table, use tabulated values.
        # For sizes > 10, compute A3/B3/B4 from the c4 approximation.
        if n in SPC_CONSTANTS:
            consts = SPC_CONSTANTS[n]
            A3 = consts["A3"]
            B3 = consts["B3"]
            B4 = consts["B4"]
            c4 = consts["c4"]
        else:
            # Approximation for c4 when n > 10
            c4 = float(1 - 1 / (4 * n) - 7 / (32 * n * n) - 19 / (128 * n**3))
            A3 = 3 / (c4 * np.sqrt(n))
            B3 = max(0.0, 1 - 3 * np.sqrt(1 - c4**2) / c4)
            B4 = 1 + 3 * np.sqrt(1 - c4**2) / c4

        self._data = arr
        self._n = n
        # Use ddof=1 for sample standard deviation within each subgroup
        self._subgroup_means = arr.mean(axis=1)
        self._subgroup_stds = arr.std(axis=1, ddof=1)
        self._x_bar_bar = float(self._subgroup_means.mean())
        self._s_bar = float(self._subgroup_stds.mean())

        self._limits = ControlLimits(
            ucl=self._x_bar_bar + A3 * self._s_bar,
            cl=self._x_bar_bar,
            lcl=self._x_bar_bar - A3 * self._s_bar,
            ucl_r=B4 * self._s_bar,
            cl_r=self._s_bar,
            lcl_r=B3 * self._s_bar,
        )
        self._fitted = True
        return self

    def control_limits(self) -> ControlLimits:
        self._check_fitted()
        assert self._limits is not None
        return self._limits

    def evaluate_rules(self, rules: str | None = None) -> list[RuleViolation]:
        self._check_fitted()
        assert self._limits is not None and self._subgroup_means is not None
        return _run_rules(
            self._subgroup_means,
            self._limits.cl,
            self._limits.ucl,
            self._limits.lcl,
            rules,
        )

    def to_dict(self) -> dict[str, Any]:
        self._check_fitted()
        assert (
            self._limits is not None
            and self._subgroup_means is not None
            and self._subgroup_stds is not None
        )
        return {
            "chart_type": "XBarS",
            "subgroup_size": self._n,
            "n_subgroups": len(self._subgroup_means),
            "x_bar_bar": self._x_bar_bar,
            "s_bar": self._s_bar,
            "subgroup_means": self._subgroup_means.tolist(),
            "subgroup_stds": self._subgroup_stds.tolist(),
            "control_limits": self._limits.model_dump(),
        }

    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("Call .fit(data) before using the chart")

    @property
    def subgroup_means(self) -> np.ndarray:
        self._check_fitted()
        assert self._subgroup_means is not None
        return self._subgroup_means

    @property
    def subgroup_stds(self) -> np.ndarray:
        self._check_fitted()
        assert self._subgroup_stds is not None
        return self._subgroup_stds


class IMRChart:
    """Individuals and Moving Range chart (subgroup size = 1).

    Uses the conventional constants for a moving range of span 2:
    E2 = 2.66, D3 = 0, D4 = 3.267, d2 = 1.128.
    """

    # Constants for moving-range span = 2
    _E2 = 2.660
    _D3 = 0.000
    _D4 = 3.267
    _d2 = 1.128

    def __init__(self) -> None:
        self._fitted = False
        self._data: np.ndarray | None = None
        self._moving_ranges: np.ndarray | None = None
        self._x_bar: float = 0.0
        self._mr_bar: float = 0.0
        self._limits: ControlLimits | None = None

    def fit(self, data: ArrayLike) -> IMRChart:
        arr = np.asarray(data, dtype=float).ravel()
        if arr.size < 2:
            raise ValueError("Need at least 2 individual measurements")

        self._data = arr
        self._moving_ranges = np.abs(np.diff(arr))
        self._x_bar = float(arr.mean())
        self._mr_bar = float(self._moving_ranges.mean())

        self._limits = ControlLimits(
            ucl=self._x_bar + self._E2 * self._mr_bar,
            cl=self._x_bar,
            lcl=self._x_bar - self._E2 * self._mr_bar,
            ucl_r=self._D4 * self._mr_bar,
            cl_r=self._mr_bar,
            lcl_r=self._D3 * self._mr_bar,
        )
        self._fitted = True
        return self

    def control_limits(self) -> ControlLimits:
        self._check_fitted()
        assert self._limits is not None
        return self._limits

    def evaluate_rules(self, rules: str | None = None) -> list[RuleViolation]:
        self._check_fitted()
        assert self._limits is not None and self._data is not None
        return _run_rules(
            self._data,
            self._limits.cl,
            self._limits.ucl,
            self._limits.lcl,
            rules,
        )

    def to_dict(self) -> dict[str, Any]:
        self._check_fitted()
        assert (
            self._limits is not None and self._data is not None and self._moving_ranges is not None
        )
        return {
            "chart_type": "IMR",
            "n_observations": len(self._data),
            "x_bar": self._x_bar,
            "mr_bar": self._mr_bar,
            "individuals": self._data.tolist(),
            "moving_ranges": self._moving_ranges.tolist(),
            "control_limits": self._limits.model_dump(),
        }

    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("Call .fit(data) before using the chart")

    @property
    def individuals(self) -> np.ndarray:
        self._check_fitted()
        assert self._data is not None
        return self._data

    @property
    def moving_ranges(self) -> np.ndarray:
        self._check_fitted()
        assert self._moving_ranges is not None
        return self._moving_ranges


# ===================================================================
# Attribute control charts
# ===================================================================


class PChart:
    """Proportion defective (p) chart for attribute data.

    Parameters
    ----------
    data : 1-D array
        Number of defectives in each sample.
    sample_sizes : int or 1-D array
        Sample size(s).  A scalar means all samples have the same size.
    """

    def __init__(self) -> None:
        self._fitted = False
        self._defectives: np.ndarray | None = None
        self._sample_sizes: np.ndarray | None = None
        self._proportions: np.ndarray | None = None
        self._p_bar: float = 0.0
        self._limits: ControlLimits | None = None

    def fit(
        self,
        data: ArrayLike,
        sample_sizes: int | ArrayLike | None = None,
    ) -> PChart:
        defectives = np.asarray(data, dtype=float).ravel()
        if defectives.size < 2:
            raise ValueError("Need at least 2 samples")

        if sample_sizes is None:
            raise ValueError("sample_sizes is required for a P chart")
        sizes = np.broadcast_to(
            np.asarray(sample_sizes, dtype=float),
            defectives.shape,
        ).copy()

        if np.any(sizes <= 0):
            raise ValueError("All sample sizes must be positive")

        self._defectives = defectives
        self._sample_sizes = sizes
        self._proportions = defectives / sizes
        self._p_bar = float(defectives.sum() / sizes.sum())

        # Use average sample size for a single set of control limits
        n_avg = float(sizes.mean())
        sigma = np.sqrt(self._p_bar * (1 - self._p_bar) / n_avg)

        self._limits = ControlLimits(
            ucl=self._p_bar + 3 * sigma,
            cl=self._p_bar,
            lcl=max(0.0, self._p_bar - 3 * sigma),
        )
        self._fitted = True
        return self

    def control_limits(self) -> ControlLimits:
        self._check_fitted()
        assert self._limits is not None
        return self._limits

    def evaluate_rules(self, rules: str | None = None) -> list[RuleViolation]:
        self._check_fitted()
        assert self._limits is not None and self._proportions is not None
        return _run_rules(
            self._proportions,
            self._limits.cl,
            self._limits.ucl,
            self._limits.lcl,
            rules,
        )

    def to_dict(self) -> dict[str, Any]:
        self._check_fitted()
        assert (
            self._limits is not None
            and self._defectives is not None
            and self._proportions is not None
            and self._sample_sizes is not None
        )
        return {
            "chart_type": "P",
            "n_samples": len(self._defectives),
            "p_bar": self._p_bar,
            "proportions": self._proportions.tolist(),
            "defectives": self._defectives.tolist(),
            "sample_sizes": self._sample_sizes.tolist(),
            "control_limits": self._limits.model_dump(),
        }

    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("Call .fit(data, sample_sizes) before using the chart")

    @property
    def proportions(self) -> np.ndarray:
        self._check_fitted()
        assert self._proportions is not None
        return self._proportions


class NPChart:
    """Number of defectives (np) chart for attribute data.

    All samples must have the same size *n*.
    """

    def __init__(self) -> None:
        self._fitted = False
        self._defectives: np.ndarray | None = None
        self._n: int = 0
        self._np_bar: float = 0.0
        self._p_bar: float = 0.0
        self._limits: ControlLimits | None = None

    def fit(
        self,
        data: ArrayLike,
        sample_size: int | None = None,
    ) -> NPChart:
        defectives = np.asarray(data, dtype=float).ravel()
        if defectives.size < 2:
            raise ValueError("Need at least 2 samples")
        if sample_size is None:
            raise ValueError("sample_size (constant n) is required for an NP chart")
        if sample_size <= 0:
            raise ValueError("sample_size must be positive")

        self._defectives = defectives
        self._n = int(sample_size)
        self._np_bar = float(defectives.mean())
        self._p_bar = self._np_bar / self._n

        sigma = np.sqrt(self._np_bar * (1 - self._p_bar))

        self._limits = ControlLimits(
            ucl=self._np_bar + 3 * sigma,
            cl=self._np_bar,
            lcl=max(0.0, self._np_bar - 3 * sigma),
        )
        self._fitted = True
        return self

    def control_limits(self) -> ControlLimits:
        self._check_fitted()
        assert self._limits is not None
        return self._limits

    def evaluate_rules(self, rules: str | None = None) -> list[RuleViolation]:
        self._check_fitted()
        assert self._limits is not None and self._defectives is not None
        return _run_rules(
            self._defectives,
            self._limits.cl,
            self._limits.ucl,
            self._limits.lcl,
            rules,
        )

    def to_dict(self) -> dict[str, Any]:
        self._check_fitted()
        assert self._limits is not None and self._defectives is not None
        return {
            "chart_type": "NP",
            "n_samples": len(self._defectives),
            "sample_size": self._n,
            "np_bar": self._np_bar,
            "p_bar": self._p_bar,
            "defectives": self._defectives.tolist(),
            "control_limits": self._limits.model_dump(),
        }

    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("Call .fit(data, sample_size) before using the chart")

    @property
    def defectives(self) -> np.ndarray:
        self._check_fitted()
        assert self._defectives is not None
        return self._defectives


class CChart:
    """Count of defects (c) chart for constant area of opportunity."""

    def __init__(self) -> None:
        self._fitted = False
        self._counts: np.ndarray | None = None
        self._c_bar: float = 0.0
        self._limits: ControlLimits | None = None

    def fit(self, data: ArrayLike) -> CChart:
        counts = np.asarray(data, dtype=float).ravel()
        if counts.size < 2:
            raise ValueError("Need at least 2 samples")

        self._counts = counts
        self._c_bar = float(counts.mean())

        sigma = np.sqrt(self._c_bar)

        self._limits = ControlLimits(
            ucl=self._c_bar + 3 * sigma,
            cl=self._c_bar,
            lcl=max(0.0, self._c_bar - 3 * sigma),
        )
        self._fitted = True
        return self

    def control_limits(self) -> ControlLimits:
        self._check_fitted()
        assert self._limits is not None
        return self._limits

    def evaluate_rules(self, rules: str | None = None) -> list[RuleViolation]:
        self._check_fitted()
        assert self._limits is not None and self._counts is not None
        return _run_rules(
            self._counts,
            self._limits.cl,
            self._limits.ucl,
            self._limits.lcl,
            rules,
        )

    def to_dict(self) -> dict[str, Any]:
        self._check_fitted()
        assert self._limits is not None and self._counts is not None
        return {
            "chart_type": "C",
            "n_samples": len(self._counts),
            "c_bar": self._c_bar,
            "counts": self._counts.tolist(),
            "control_limits": self._limits.model_dump(),
        }

    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("Call .fit(data) before using the chart")

    @property
    def counts(self) -> np.ndarray:
        self._check_fitted()
        assert self._counts is not None
        return self._counts


class UChart:
    """Defects per unit (u) chart for variable area of opportunity."""

    def __init__(self) -> None:
        self._fitted = False
        self._defects: np.ndarray | None = None
        self._inspection_units: np.ndarray | None = None
        self._rates: np.ndarray | None = None
        self._u_bar: float = 0.0
        self._limits: ControlLimits | None = None

    def fit(
        self,
        data: ArrayLike,
        inspection_units: int | ArrayLike | None = None,
    ) -> UChart:
        defects = np.asarray(data, dtype=float).ravel()
        if defects.size < 2:
            raise ValueError("Need at least 2 samples")

        if inspection_units is None:
            raise ValueError("inspection_units (n) is required for a U chart")
        units = np.broadcast_to(
            np.asarray(inspection_units, dtype=float),
            defects.shape,
        ).copy()

        if np.any(units <= 0):
            raise ValueError("All inspection unit counts must be positive")

        self._defects = defects
        self._inspection_units = units
        self._rates = defects / units
        self._u_bar = float(defects.sum() / units.sum())

        # Use average inspection units for single control limits
        n_avg = float(units.mean())
        sigma = np.sqrt(self._u_bar / n_avg)

        self._limits = ControlLimits(
            ucl=self._u_bar + 3 * sigma,
            cl=self._u_bar,
            lcl=max(0.0, self._u_bar - 3 * sigma),
        )
        self._fitted = True
        return self

    def control_limits(self) -> ControlLimits:
        self._check_fitted()
        assert self._limits is not None
        return self._limits

    def evaluate_rules(self, rules: str | None = None) -> list[RuleViolation]:
        self._check_fitted()
        assert self._limits is not None and self._rates is not None
        return _run_rules(
            self._rates,
            self._limits.cl,
            self._limits.ucl,
            self._limits.lcl,
            rules,
        )

    def to_dict(self) -> dict[str, Any]:
        self._check_fitted()
        assert (
            self._limits is not None
            and self._defects is not None
            and self._rates is not None
            and self._inspection_units is not None
        )
        return {
            "chart_type": "U",
            "n_samples": len(self._defects),
            "u_bar": self._u_bar,
            "rates": self._rates.tolist(),
            "defects": self._defects.tolist(),
            "inspection_units": self._inspection_units.tolist(),
            "control_limits": self._limits.model_dump(),
        }

    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("Call .fit(data, inspection_units) before using the chart")

    @property
    def rates(self) -> np.ndarray:
        self._check_fitted()
        assert self._rates is not None
        return self._rates
