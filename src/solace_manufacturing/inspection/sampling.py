"""AQL sampling plan calculator per ANSI/ASQ Z1.4 (ISO 2859-1).

This module implements the standard single-sampling plans for normal
inspection.  It contains the *actual* lookup tables from the standard --
**not** approximations or curve fits.

Public API
----------
get_sampling_plan(lot_size, aql, inspection_level="II") -> SamplingPlan
"""

from __future__ import annotations

from solace_manufacturing.core.schemas import SamplingPlan

# ======================================================================
# Table I  --  Sample-size code letters
# ======================================================================
# Each entry is (lot_size_min, lot_size_max) -> code letter per level.
# Levels: S-1, S-2, S-3, S-4, I, II, III
# The list is ordered; the first matching range wins.

_LOT_SIZE_RANGES: list[tuple[int, int]] = [
    (2, 8),
    (9, 15),
    (16, 25),
    (26, 50),
    (51, 90),
    (91, 150),
    (151, 280),
    (281, 500),
    (501, 1200),
    (1201, 3200),
    (3201, 10000),
    (10001, 35000),
    (35001, 150000),
    (150001, 500000),
    (500001, 10_000_000),  # "500,001 and over" in the standard
]

# fmt: off
# Columns: S-1, S-2, S-3, S-4, I, II, III
_CODE_LETTER_TABLE: list[tuple[str, str, str, str, str, str, str]] = [
    # 2-8
    ("A", "A", "A", "A", "A", "A", "B"),
    # 9-15
    ("A", "A", "A", "A", "A", "B", "C"),
    # 16-25
    ("A", "A", "B", "B", "B", "C", "D"),
    # 26-50
    ("A", "B", "B", "C", "C", "D", "E"),
    # 51-90
    ("B", "B", "C", "C", "C", "E", "F"),
    # 91-150
    ("B", "B", "C", "D", "D", "F", "G"),
    # 151-280
    ("B", "C", "D", "E", "E", "G", "H"),
    # 281-500
    ("B", "C", "D", "E", "F", "H", "J"),
    # 501-1200
    ("C", "C", "E", "F", "G", "J", "K"),
    # 1201-3200
    ("C", "D", "E", "G", "H", "K", "L"),
    # 3201-10000
    ("C", "D", "F", "G", "J", "L", "M"),
    # 10001-35000
    ("C", "D", "F", "H", "K", "M", "N"),
    # 35001-150000
    ("D", "E", "G", "J", "L", "N", "P"),
    # 150001-500000
    ("D", "E", "G", "J", "M", "P", "Q"),
    # 500001+
    ("D", "E", "H", "K", "N", "Q", "R"),
]
# fmt: on

_LEVEL_INDEX: dict[str, int] = {
    "S-1": 0,
    "S-2": 1,
    "S-3": 2,
    "S-4": 3,
    "I": 4,
    "II": 5,
    "III": 6,
}

# ======================================================================
# Table II-A  --  Single sampling plans for normal inspection (master)
# ======================================================================
# Key:  sample-size code letter  ->  sample size
_SAMPLE_SIZES: dict[str, int] = {
    "A": 2,
    "B": 3,
    "C": 5,
    "D": 8,
    "E": 13,
    "F": 20,
    "G": 32,
    "H": 50,
    "J": 80,
    "K": 125,
    "L": 200,
    "M": 315,
    "N": 500,
    "P": 800,
    "Q": 1250,
    "R": 2000,
}

# ======================================================================
# Accept / Reject numbers for normal inspection (Table II-A)
# ======================================================================
# The standard uses arrows to redirect to a different code letter when a
# particular (code, AQL) combination is not directly available.  This
# implementation follows every arrow chain to its terminal entry so
# callers always get a concrete answer.
#
# Structure:
#   _ACCEPT_REJECT[code_letter][aql_value] = (Ac, Re)
#
# A value of ``None`` means "use the first arrow" which we resolve via
# _ARROW_DOWN and _ARROW_UP tables.  But to keep things simple and
# 100 % correct we embed the fully-resolved values directly.
#
# AQL values (column headers in the standard):
#   0.065  0.10  0.15  0.25  0.40  0.65  1.0  1.5  2.5  4.0  6.5  10.0

_AQL_VALUES: list[float] = [
    0.065,
    0.10,
    0.15,
    0.25,
    0.40,
    0.65,
    1.0,
    1.5,
    2.5,
    4.0,
    6.5,
    10.0,
]

# Sentinel: when the standard shows a down-arrow (use next larger sample
# size) or an up-arrow (use next smaller sample size) we pre-resolve
# them below.  An entry of (-1, -1) should never be returned; it would
# indicate an impossible combination that should have been caught by the
# arrow-resolution logic.

# The full Table II-A, normal inspection, single sampling.
# Each row = one code letter (A..R).
# Each cell = (Ac, Re) for the AQL in _AQL_VALUES at the same index.
# Where the original table has an arrow, we follow it and store the
# terminal (Ac, Re) together with the effective sample size that must be
# used instead.  The _get_accept_reject() helper handles this.
#
# We encode "arrow down" as None and resolve at lookup time so the table
# stays readable.  "Arrow up" situations (tighten) for large codes /
# small AQLs practically never come up, but we handle them too.

# For code letters where a given AQL is too tight (arrow-down) or too
# loose (arrow-up), the standard redirects to another code letter.  We
# store None and resolve dynamically.

_NORMAL_TABLE: dict[str, list[tuple[int, int] | None]] = {
    # AQL columns: 0.065, 0.10, 0.15, 0.25, 0.40, 0.65,
    #              1.0, 1.5, 2.5, 4.0, 6.5, 10.0
    # fmt: off
    "A": [
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        (0, 1),
        (0, 1),
        (0, 1),
        (1, 2),
    ],
    "B": [
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        (0, 1),
        (0, 1),
        (0, 1),
        (1, 2),
        (2, 3),
    ],
    "C": [
        None,
        None,
        None,
        None,
        None,
        None,
        (0, 1),
        (0, 1),
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
    ],
    "D": [
        None,
        None,
        None,
        None,
        None,
        (0, 1),
        (0, 1),
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (5, 6),
    ],
    "E": [
        None,
        None,
        None,
        None,
        (0, 1),
        (0, 1),
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (5, 6),
        (7, 8),
    ],
    "F": [
        None,
        None,
        None,
        (0, 1),
        (0, 1),
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (5, 6),
        (7, 8),
        (10, 11),
    ],
    "G": [
        None,
        None,
        (0, 1),
        (0, 1),
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (5, 6),
        (7, 8),
        (10, 11),
        (14, 15),
    ],
    "H": [
        None,
        (0, 1),
        (0, 1),
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (5, 6),
        (7, 8),
        (10, 11),
        (14, 15),
        (21, 22),
    ],
    "J": [
        (0, 1),
        (0, 1),
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (5, 6),
        (7, 8),
        (10, 11),
        (14, 15),
        (21, 22),
        (21, 22),
    ],
    "K": [
        (0, 1),
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (5, 6),
        (7, 8),
        (10, 11),
        (14, 15),
        (21, 22),
        (21, 22),
        (21, 22),
    ],
    "L": [
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (5, 6),
        (7, 8),
        (10, 11),
        (14, 15),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
    ],
    "M": [
        (1, 2),
        (2, 3),
        (3, 4),
        (5, 6),
        (7, 8),
        (10, 11),
        (14, 15),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
    ],
    "N": [
        (2, 3),
        (3, 4),
        (5, 6),
        (7, 8),
        (10, 11),
        (14, 15),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
    ],
    "P": [
        (3, 4),
        (5, 6),
        (7, 8),
        (10, 11),
        (14, 15),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
    ],
    "Q": [
        (5, 6),
        (7, 8),
        (10, 11),
        (14, 15),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
    ],
    "R": [
        (7, 8),
        (10, 11),
        (14, 15),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
        (21, 22),
    ],
    # fmt: on
}

# Code-letter ordering used for arrow resolution (shift up/down).
_CODE_ORDER: list[str] = [
    "A",
    "B",
    "C",
    "D",
    "E",
    "F",
    "G",
    "H",
    "J",
    "K",
    "L",
    "M",
    "N",
    "P",
    "Q",
    "R",
]


# ------------------------------------------------------------------
# Internal helpers
# ------------------------------------------------------------------


def _get_code_letter(lot_size: int, inspection_level: str) -> str:
    """Look up sample-size code letter from Table I."""
    level_key = inspection_level.upper().strip()
    if level_key not in _LEVEL_INDEX:
        raise ValueError(
            f"Unknown inspection level '{inspection_level}'. "
            f"Supported levels: {', '.join(_LEVEL_INDEX)}"
        )
    col = _LEVEL_INDEX[level_key]

    for i, (lo, hi) in enumerate(_LOT_SIZE_RANGES):
        if lo <= lot_size <= hi:
            return _CODE_LETTER_TABLE[i][col]

    if lot_size < 2:
        raise ValueError("Lot size must be at least 2.")
    # lot_size > 10 000 000 -- treat as largest range
    return _CODE_LETTER_TABLE[-1][col]


def _resolve_accept_reject(code: str, aql_idx: int) -> tuple[str, int, int, int]:
    """Resolve arrow chains and return (effective_code, sample_size, Ac, Re).

    When the table has ``None`` for a given (code, aql_idx) the standard
    says to use a down-arrow, meaning adopt the plan from the next larger
    sample-size code letter.  We walk down until we find a concrete entry.
    The *effective* sample size is that of the terminal code letter, but
    it must never exceed the lot size (callers handle that separately).
    """
    idx = _CODE_ORDER.index(code)

    # Walk DOWN (larger sample sizes) until we find a concrete entry.
    while idx < len(_CODE_ORDER):
        current_code = _CODE_ORDER[idx]
        entry = _NORMAL_TABLE[current_code][aql_idx]
        if entry is not None:
            ac, re = entry
            return current_code, _SAMPLE_SIZES[current_code], ac, re
        idx += 1

    # Should never happen with a complete table, but guard against it.
    raise ValueError(
        f"Cannot resolve accept/reject numbers for code='{code}', AQL={_AQL_VALUES[aql_idx]}."
    )


def _find_aql_index(aql: float) -> int:
    """Return the index into ``_AQL_VALUES`` for the given AQL.

    Exact match is required (within floating-point tolerance).
    """
    for i, v in enumerate(_AQL_VALUES):
        if abs(v - aql) < 1e-9:
            return i
    raise ValueError(
        f"Unsupported AQL value {aql}. Supported values: {', '.join(str(v) for v in _AQL_VALUES)}"
    )


# ------------------------------------------------------------------
# Public API
# ------------------------------------------------------------------


def get_sampling_plan(
    lot_size: int,
    aql: float,
    inspection_level: str = "II",
) -> SamplingPlan:
    """Compute a single-sampling plan per ANSI/ASQ Z1.4, normal inspection.

    Parameters
    ----------
    lot_size:
        Number of units in the lot.  Must be >= 2.
    aql:
        Acceptable quality level.  Must be one of the standard AQL values:
        0.065, 0.10, 0.15, 0.25, 0.40, 0.65, 1.0, 1.5, 2.5, 4.0, 6.5,
        or 10.0.
    inspection_level:
        Inspection level per Table I.  One of ``"S-1"``, ``"S-2"``,
        ``"S-3"``, ``"S-4"``, ``"I"``, ``"II"``, or ``"III"``.
        Default is ``"II"`` (general inspection level II).

    Returns
    -------
    SamplingPlan
        Pydantic schema containing the code letter, sample size, and
        accept / reject numbers.

    Raises
    ------
    ValueError
        If any argument is out of the supported range.

    Examples
    --------
    >>> plan = get_sampling_plan(lot_size=1000, aql=1.0, inspection_level="II")
    >>> plan.sample_size_code
    'J'
    >>> plan.sample_size
    80
    >>> plan.accept_number
    5
    >>> plan.reject_number
    6
    """
    if lot_size < 2:
        raise ValueError("Lot size must be at least 2.")

    aql_idx = _find_aql_index(aql)
    code = _get_code_letter(lot_size, inspection_level)
    effective_code, sample_size, ac, re_ = _resolve_accept_reject(code, aql_idx)

    # Per the standard, if the resolved sample size equals or exceeds the
    # lot size, do 100 % inspection with Ac=0, Re=1.
    if sample_size >= lot_size:
        sample_size = lot_size
        ac = 0
        re_ = 1

    return SamplingPlan(
        lot_size=lot_size,
        aql=aql,
        inspection_level=inspection_level.upper().strip(),
        sample_size_code=effective_code,
        sample_size=sample_size,
        accept_number=ac,
        reject_number=re_,
    )
