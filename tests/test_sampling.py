"""Tests for inspection/sampling.py -- AQL sampling plan calculator."""

from __future__ import annotations

import pytest

from solace_manufacturing.inspection.sampling import get_sampling_plan

# =====================================================================
# Basic sampling plan calculations at inspection level II (default)
# =====================================================================


class TestGetSamplingPlanLevelII:
    """Verify sampling plans at general inspection level II."""

    def test_small_lot_50_units_aql_1(self):
        plan = get_sampling_plan(lot_size=50, aql=1.0)
        # Lot 26-50, Level II -> code D, sample size 8
        assert plan.sample_size_code == "D"
        assert plan.sample_size == 8
        assert plan.inspection_level == "II"

    def test_medium_lot_1000_units_aql_1(self):
        plan = get_sampling_plan(lot_size=1000, aql=1.0)
        # Lot 501-1200, Level II -> code J, sample size 80
        assert plan.sample_size_code == "J"
        assert plan.sample_size == 80
        assert plan.accept_number == 5
        assert plan.reject_number == 6

    def test_large_lot_5000_units_aql_2_5(self):
        plan = get_sampling_plan(lot_size=5000, aql=2.5)
        # Lot 3201-10000, Level II -> code L, sample size 200
        assert plan.sample_size_code == "L"
        assert plan.sample_size == 200
        assert plan.accept_number == 21
        assert plan.reject_number == 22

    def test_lot_size_preserved_in_result(self):
        plan = get_sampling_plan(lot_size=300, aql=0.65)
        assert plan.lot_size == 300
        assert plan.aql == 0.65

    def test_aql_preserved_in_result(self):
        plan = get_sampling_plan(lot_size=100, aql=4.0)
        assert plan.aql == 4.0

    def test_very_large_lot_1_million(self):
        plan = get_sampling_plan(lot_size=1_000_000, aql=1.0)
        # Lot 500001+, Level II -> code Q, sample size 1250
        assert plan.sample_size_code == "Q"
        assert plan.sample_size == 1250

    def test_lot_10_million(self):
        plan = get_sampling_plan(lot_size=10_000_000, aql=1.0)
        assert plan.sample_size_code == "Q"

    def test_lot_over_10_million_treated_as_largest(self):
        # Lot sizes beyond the table range use the last row.
        plan = get_sampling_plan(lot_size=50_000_000, aql=1.0)
        assert plan.sample_size_code == "Q"


# =====================================================================
# All inspection levels
# =====================================================================


class TestInspectionLevels:
    """Verify different inspection levels produce correct code letters."""

    @pytest.mark.parametrize(
        "level, expected_code",
        [
            ("I", "F"),
            ("II", "H"),
            ("III", "J"),
        ],
    )
    def test_general_levels_lot_500(self, level, expected_code):
        plan = get_sampling_plan(lot_size=500, aql=2.5, inspection_level=level)
        assert plan.sample_size_code == expected_code

    @pytest.mark.parametrize(
        "level, expected_code",
        [
            ("S-1", "B"),
            ("S-2", "C"),
            ("S-3", "D"),
            ("S-4", "E"),
        ],
    )
    def test_special_levels_lot_500(self, level, expected_code):
        plan = get_sampling_plan(lot_size=500, aql=2.5, inspection_level=level)
        assert plan.sample_size_code == expected_code

    def test_level_case_insensitive(self):
        plan_upper = get_sampling_plan(lot_size=100, aql=1.0, inspection_level="II")
        plan_lower = get_sampling_plan(lot_size=100, aql=1.0, inspection_level="ii")
        assert plan_upper.sample_size_code == plan_lower.sample_size_code

    def test_level_with_whitespace(self):
        plan = get_sampling_plan(lot_size=100, aql=1.0, inspection_level="  II  ")
        assert plan.inspection_level == "II"

    def test_level_s1_small_lot(self):
        plan = get_sampling_plan(lot_size=5, aql=10.0, inspection_level="S-1")
        # Lot 2-8, S-1 -> code A
        assert plan.sample_size_code == "A"

    def test_level_iii_gives_larger_sample_than_ii(self):
        plan_ii = get_sampling_plan(lot_size=1000, aql=1.0, inspection_level="II")
        plan_iii = get_sampling_plan(lot_size=1000, aql=1.0, inspection_level="III")
        assert plan_iii.sample_size >= plan_ii.sample_size


# =====================================================================
# Edge cases
# =====================================================================


class TestEdgeCases:
    """Boundary and error conditions."""

    def test_smallest_valid_lot_size(self):
        plan = get_sampling_plan(lot_size=2, aql=10.0)
        assert plan.lot_size == 2
        # Sample size should not exceed lot size.
        assert plan.sample_size <= plan.lot_size

    def test_lot_size_one_raises(self):
        with pytest.raises(ValueError, match="at least 2"):
            get_sampling_plan(lot_size=1, aql=1.0)

    def test_lot_size_zero_raises(self):
        with pytest.raises(ValueError, match="at least 2"):
            get_sampling_plan(lot_size=0, aql=1.0)

    def test_negative_lot_size_raises(self):
        with pytest.raises(ValueError, match="at least 2"):
            get_sampling_plan(lot_size=-5, aql=1.0)

    def test_unsupported_aql_raises(self):
        with pytest.raises(ValueError, match="Unsupported AQL"):
            get_sampling_plan(lot_size=100, aql=0.5)

    def test_invalid_inspection_level_raises(self):
        with pytest.raises(ValueError, match="Unknown inspection level"):
            get_sampling_plan(lot_size=100, aql=1.0, inspection_level="IV")

    def test_100_pct_inspection_when_sample_exceeds_lot(self):
        # Very small lot with tight AQL that resolves to a sample size
        # larger than the lot -> 100% inspection with Ac=0, Re=1.
        plan = get_sampling_plan(lot_size=3, aql=0.065, inspection_level="II")
        assert plan.sample_size == plan.lot_size
        assert plan.accept_number == 0
        assert plan.reject_number == 1


# =====================================================================
# Accept / reject number validation
# =====================================================================


class TestAcceptRejectNumbers:
    """Verify accept/reject values from the AQL table."""

    def test_reject_is_accept_plus_one(self):
        # For normal inspection, Re = Ac + 1 in all standard entries.
        plan = get_sampling_plan(lot_size=500, aql=1.0)
        assert plan.reject_number == plan.accept_number + 1

    def test_accept_zero_for_tight_aql(self):
        plan = get_sampling_plan(lot_size=500, aql=0.065, inspection_level="II")
        assert plan.accept_number == 0
        assert plan.reject_number == 1

    @pytest.mark.parametrize(
        "aql",
        [0.065, 0.10, 0.15, 0.25, 0.40, 0.65, 1.0, 1.5, 2.5, 4.0, 6.5, 10.0],
    )
    def test_all_standard_aql_values_produce_plan(self, aql):
        plan = get_sampling_plan(lot_size=1000, aql=aql)
        assert plan.sample_size > 0
        assert plan.accept_number >= 0
        assert plan.reject_number > plan.accept_number

    def test_arrow_resolution_produces_valid_plan(self):
        # Code A with AQL 0.065 has None entries that require arrow-down resolution.
        plan = get_sampling_plan(lot_size=5, aql=0.065, inspection_level="II")
        assert plan.sample_size > 0
        assert plan.reject_number >= 1


# =====================================================================
# Return type
# =====================================================================


class TestReturnType:
    """Verify the returned SamplingPlan schema."""

    def test_returns_sampling_plan_instance(self):
        from solace_manufacturing.core.schemas import SamplingPlan

        plan = get_sampling_plan(lot_size=100, aql=1.0)
        assert isinstance(plan, SamplingPlan)

    def test_plan_is_serializable(self):
        plan = get_sampling_plan(lot_size=100, aql=1.0)
        d = plan.model_dump()
        assert "sample_size" in d
        assert "accept_number" in d
        assert "reject_number" in d
        assert "sample_size_code" in d
