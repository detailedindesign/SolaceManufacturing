"""Western Electric and Nelson rules for control-chart pattern detection.

Each rule function accepts ``(data, cl, ucl, lcl)`` where *data* is a 1-D
NumPy array of plotted statistics, *cl* is the center line, *ucl* the upper
control limit, and *lcl* the lower control limit.  Each returns a list of
integer indices identifying the points that participate in a violation.

The public entry points are :func:`evaluate_western_electric` and
:func:`evaluate_nelson`, which run the full rule sets and return typed
:class:`~solace_manufacturing.core.schemas.RuleViolation` objects.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np

from solace_manufacturing.core.schemas import RuleViolation

if TYPE_CHECKING:
    from numpy.typing import ArrayLike

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _as_array(data: ArrayLike) -> np.ndarray:
    return np.asarray(data, dtype=float).ravel()


def _sigma_zones(data: np.ndarray, cl: float, ucl: float, lcl: float) -> tuple[float, float]:
    """Compute zone boundaries (1-sigma and 2-sigma) from 3-sigma limits."""
    one_sigma = (ucl - cl) / 3.0
    return cl, one_sigma


# ===================================================================
# Western Electric Rules  (4 rules)
# ===================================================================


def western_electric_rule_1(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Rule 1: Any single point beyond 3-sigma."""
    arr = _as_array(data)
    return [int(i) for i in np.where((arr > ucl) | (arr < lcl))[0]]


def western_electric_rule_2(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Rule 2: 2 of 3 consecutive points beyond 2-sigma on the same side."""
    arr = _as_array(data)
    _, one_sigma = _sigma_zones(arr, cl, ucl, lcl)
    upper_2s = cl + 2 * one_sigma
    lower_2s = cl - 2 * one_sigma
    n = len(arr)
    violating: set[int] = set()
    for i in range(n - 2):
        window = arr[i : i + 3]
        # Upper side
        beyond_upper = window > upper_2s
        if beyond_upper.sum() >= 2:
            violating.update(int(i + j) for j in np.where(beyond_upper)[0])
        # Lower side
        beyond_lower = window < lower_2s
        if beyond_lower.sum() >= 2:
            violating.update(int(i + j) for j in np.where(beyond_lower)[0])
    return sorted(violating)


def western_electric_rule_3(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Rule 3: 4 of 5 consecutive points beyond 1-sigma on the same side."""
    arr = _as_array(data)
    _, one_sigma = _sigma_zones(arr, cl, ucl, lcl)
    upper_1s = cl + one_sigma
    lower_1s = cl - one_sigma
    n = len(arr)
    violating: set[int] = set()
    for i in range(n - 4):
        window = arr[i : i + 5]
        beyond_upper = window > upper_1s
        if beyond_upper.sum() >= 4:
            violating.update(int(i + j) for j in np.where(beyond_upper)[0])
        beyond_lower = window < lower_1s
        if beyond_lower.sum() >= 4:
            violating.update(int(i + j) for j in np.where(beyond_lower)[0])
    return sorted(violating)


def western_electric_rule_4(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Rule 4: 8 consecutive points on the same side of the center line."""
    arr = _as_array(data)
    n = len(arr)
    violating: set[int] = set()
    above = arr > cl
    below = arr < cl
    for i in range(n - 7):
        window_above = above[i : i + 8]
        window_below = below[i : i + 8]
        if window_above.all() or window_below.all():
            violating.update(range(i, i + 8))
    return sorted(violating)


# ===================================================================
# Nelson Rules (8 rules)
# ===================================================================


def nelson_rule_1(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Nelson Rule 1: 1 point beyond 3-sigma (same as WE Rule 1)."""
    return western_electric_rule_1(data, cl, ucl, lcl)


def nelson_rule_2(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Nelson Rule 2: 9 points in a row on the same side of the center."""
    arr = _as_array(data)
    n = len(arr)
    violating: set[int] = set()
    above = arr > cl
    below = arr < cl
    for i in range(n - 8):
        w_above = above[i : i + 9]
        w_below = below[i : i + 9]
        if w_above.all() or w_below.all():
            violating.update(range(i, i + 9))
    return sorted(violating)


def nelson_rule_3(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Nelson Rule 3: 6 points in a row steadily increasing or decreasing."""
    arr = _as_array(data)
    n = len(arr)
    violating: set[int] = set()
    if n < 6:
        return []
    diffs = np.diff(arr)
    for i in range(n - 5):
        segment = diffs[i : i + 5]
        if np.all(segment > 0) or np.all(segment < 0):
            violating.update(range(i, i + 6))
    return sorted(violating)


def nelson_rule_4(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Nelson Rule 4: 14 points in a row alternating up and down."""
    arr = _as_array(data)
    n = len(arr)
    violating: set[int] = set()
    if n < 14:
        return []
    diffs = np.diff(arr)
    # Signs must alternate: each consecutive pair of diffs has opposite sign
    sign_changes = diffs[:-1] * diffs[1:] < 0  # True where sign alternates
    for i in range(len(sign_changes) - 12):
        if sign_changes[i : i + 13].all():
            # 13 alternations span 14 points (indices i to i+13 in original)
            violating.update(range(i, i + 14))
    return sorted(violating)


def nelson_rule_5(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Nelson Rule 5: 2 of 3 points beyond 2-sigma on the same side."""
    return western_electric_rule_2(data, cl, ucl, lcl)


def nelson_rule_6(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Nelson Rule 6: 4 of 5 points beyond 1-sigma on the same side."""
    return western_electric_rule_3(data, cl, ucl, lcl)


def nelson_rule_7(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Nelson Rule 7: 15 consecutive points within 1-sigma of the center."""
    arr = _as_array(data)
    _, one_sigma = _sigma_zones(arr, cl, ucl, lcl)
    upper_1s = cl + one_sigma
    lower_1s = cl - one_sigma
    n = len(arr)
    violating: set[int] = set()
    within = (arr >= lower_1s) & (arr <= upper_1s)
    for i in range(n - 14):
        if within[i : i + 15].all():
            violating.update(range(i, i + 15))
    return sorted(violating)


def nelson_rule_8(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[int]:
    """Nelson Rule 8: 8 points in a row beyond 1-sigma on *either* side
    (none within 1-sigma)."""
    arr = _as_array(data)
    _, one_sigma = _sigma_zones(arr, cl, ucl, lcl)
    upper_1s = cl + one_sigma
    lower_1s = cl - one_sigma
    n = len(arr)
    violating: set[int] = set()
    beyond = (arr > upper_1s) | (arr < lower_1s)
    for i in range(n - 7):
        if beyond[i : i + 8].all():
            violating.update(range(i, i + 8))
    return sorted(violating)


# ===================================================================
# Aggregate evaluators
# ===================================================================

_WE_RULES = [
    (
        western_electric_rule_1,
        "WE Rule 1",
        "1 point beyond 3-sigma",
        "violation",
    ),
    (
        western_electric_rule_2,
        "WE Rule 2",
        "2 of 3 consecutive points beyond 2-sigma on same side",
        "warn",
    ),
    (
        western_electric_rule_3,
        "WE Rule 3",
        "4 of 5 consecutive points beyond 1-sigma on same side",
        "warn",
    ),
    (
        western_electric_rule_4,
        "WE Rule 4",
        "8 consecutive points on same side of center line",
        "warn",
    ),
]

_NELSON_RULES = [
    (
        nelson_rule_1,
        "Nelson Rule 1",
        "1 point beyond 3-sigma",
        "violation",
    ),
    (
        nelson_rule_2,
        "Nelson Rule 2",
        "9 points in a row on same side of center",
        "warn",
    ),
    (
        nelson_rule_3,
        "Nelson Rule 3",
        "6 points in a row steadily increasing or decreasing",
        "warn",
    ),
    (
        nelson_rule_4,
        "Nelson Rule 4",
        "14 points in a row alternating up and down",
        "warn",
    ),
    (
        nelson_rule_5,
        "Nelson Rule 5",
        "2 of 3 points beyond 2-sigma on same side",
        "warn",
    ),
    (
        nelson_rule_6,
        "Nelson Rule 6",
        "4 of 5 points beyond 1-sigma on same side",
        "warn",
    ),
    (
        nelson_rule_7,
        "Nelson Rule 7",
        "15 consecutive points within 1-sigma of center",
        "warn",
    ),
    (
        nelson_rule_8,
        "Nelson Rule 8",
        "8 points beyond 1-sigma on either side with none within",
        "warn",
    ),
]


def _evaluate_ruleset(
    ruleset: list[tuple[Any, str, str, str]],
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[RuleViolation]:
    violations: list[RuleViolation] = []
    for func, name, description, severity in ruleset:
        points = func(data, cl, ucl, lcl)
        if points:
            violations.append(
                RuleViolation(
                    rule_name=name,
                    rule_description=description,
                    points=points,
                    severity=cast("Literal['warn', 'violation']", severity),
                )
            )
    return violations


def evaluate_western_electric(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[RuleViolation]:
    """Run all four Western Electric rules and return violations found."""
    return _evaluate_ruleset(_WE_RULES, data, cl, ucl, lcl)


def evaluate_nelson(
    data: ArrayLike,
    cl: float,
    ucl: float,
    lcl: float,
) -> list[RuleViolation]:
    """Run all eight Nelson rules and return violations found."""
    return _evaluate_ruleset(_NELSON_RULES, data, cl, ucl, lcl)
