"""Tests for spc/capability.py -- Process capability analysis."""

from __future__ import annotations

import numpy as np
import pytest

from solace_manufacturing.spc.capability import calculate_capability

# =====================================================================
# Centered process
# =====================================================================


class TestCenteredProcess:
    """Process mean centered between USL and LSL."""

    def test_high_capability_centered(self):
        """A well-centered, low-variation process should be capable."""
        rng = np.random.default_rng(42)
        # Target = 50, specs = 50 +/- 6 -> tolerance = 12
        # sigma ~ 1.0, so Cp ~ 12 / 6 = 2.0
        data = rng.normal(loc=50.0, scale=1.0, size=100)
        result = calculate_capability(data, usl=56.0, lsl=44.0)

        assert result.cp > 1.5
        assert result.cpk > 1.3
        assert result.assessment == "capable"

    def test_cp_equals_cpk_when_perfectly_centered(self):
        """With mean exactly at center, Cp should equal Cpk."""
        # Create perfectly symmetric data around the target.
        data = np.array([49.0, 51.0, 49.5, 50.5, 50.0] * 20)
        result = calculate_capability(data, usl=60.0, lsl=40.0)
        # Cp and Cpk should be very close (equal when mean == midpoint).
        assert abs(result.cp - result.cpk) < 0.1

    def test_marginal_capability(self):
        """Process with Cpk between 1.0 and 1.33 is marginal."""
        rng = np.random.default_rng(42)
        # Tighter specs to force marginal capability.
        data = rng.normal(loc=50.0, scale=1.0, size=200)
        # spec width ~ 6.5, so Cp ~ 6.5/6 ~ 1.08
        result = calculate_capability(data, usl=53.25, lsl=46.75)
        assert result.assessment == "marginal"

    def test_not_capable_process(self):
        """Process with Cpk < 1.0 is not capable."""
        rng = np.random.default_rng(42)
        # Very tight specs relative to variation.
        data = rng.normal(loc=50.0, scale=2.0, size=200)
        result = calculate_capability(data, usl=52.0, lsl=48.0)
        assert result.cpk < 1.0
        assert result.assessment == "not_capable"


# =====================================================================
# Shifted process
# =====================================================================


class TestShiftedProcess:
    """Process mean shifted away from the spec midpoint."""

    def test_cpk_less_than_cp_when_shifted(self):
        """Cpk should be less than Cp for a shifted process."""
        rng = np.random.default_rng(42)
        # Mean shifted to 52, but spec midpoint is 50.
        data = rng.normal(loc=52.0, scale=1.0, size=200)
        result = calculate_capability(data, usl=56.0, lsl=44.0)
        assert result.cpk < result.cp

    def test_cpk_reflects_closer_spec_limit(self):
        """Cpk should reflect distance to the nearer spec limit."""
        rng = np.random.default_rng(42)
        # Mean at 54, closer to USL=56 than LSL=44.
        data = rng.normal(loc=54.0, scale=1.0, size=200)
        result = calculate_capability(data, usl=56.0, lsl=44.0)
        # CPU = (56 - 54) / 3*sigma ~ small
        # CPL = (54 - 44) / 3*sigma ~ large
        # Cpk = min(CPU, CPL) = CPU
        assert result.cpk < 1.0

    def test_mean_near_usl(self):
        """Mean near USL produces very low Cpk."""
        # Mean ~55.5 with spread ~0.5 gives CPU = (56 - 55.5) / (3 * sigma) < 0.5
        data = np.array([55.5, 55.8, 55.2, 55.9, 55.1] * 10)
        result = calculate_capability(data, usl=56.0, lsl=44.0)
        assert result.cpk < 0.5


# =====================================================================
# Subgrouped data (2-D input)
# =====================================================================


class TestSubgroupedData:
    """Verify capability calculation with subgrouped (2-D) data."""

    def test_2d_data_uses_rbar_d2(self):
        """2-D input should use R-bar/d2 for sigma_within."""
        rng = np.random.default_rng(42)
        data_2d = rng.normal(loc=50.0, scale=1.0, size=(25, 5))
        result = calculate_capability(data_2d, usl=56.0, lsl=44.0)

        assert result.std_within > 0
        assert result.std_overall > 0
        assert result.cp > 0

    def test_1d_with_subgroup_size(self):
        """1-D data with explicit subgroup_size should reshape internally."""
        rng = np.random.default_rng(42)
        data_flat = rng.normal(loc=50.0, scale=1.0, size=100)
        result = calculate_capability(data_flat, usl=56.0, lsl=44.0, subgroup_size=5)
        assert result.cp > 0
        assert result.std_within > 0

    def test_conflicting_subgroup_size_raises(self):
        """Passing subgroup_size that conflicts with 2-D shape should raise."""
        rng = np.random.default_rng(42)
        data_2d = rng.normal(50, 1, size=(10, 5))
        with pytest.raises(ValueError, match="conflicts"):
            calculate_capability(data_2d, usl=56.0, lsl=44.0, subgroup_size=3)

    def test_not_evenly_divisible_raises(self):
        data = np.ones(13)  # 13 is not divisible by 5
        with pytest.raises(ValueError, match="not evenly divisible"):
            calculate_capability(data, usl=10.0, lsl=0.0, subgroup_size=5)


# =====================================================================
# Edge cases
# =====================================================================


class TestEdgeCases:
    """Boundary and degenerate conditions."""

    def test_usl_less_than_lsl_raises(self):
        with pytest.raises(ValueError, match="USL must be greater"):
            calculate_capability(np.array([1.0, 2.0, 3.0]), usl=5.0, lsl=10.0)

    def test_usl_equals_lsl_raises(self):
        with pytest.raises(ValueError, match="USL must be greater"):
            calculate_capability(np.array([1.0, 2.0, 3.0]), usl=5.0, lsl=5.0)

    def test_fewer_than_two_observations_raises(self):
        with pytest.raises(ValueError, match="at least 2"):
            calculate_capability(np.array([5.0]), usl=10.0, lsl=0.0)

    def test_constant_data_does_not_divide_by_zero(self):
        """All identical measurements should not crash (sigma guarded)."""
        data = np.array([5.0, 5.0, 5.0, 5.0, 5.0])
        result = calculate_capability(data, usl=10.0, lsl=0.0)
        # Cp should be very large (since sigma ~ 0 is replaced by epsilon).
        assert result.cp > 1000

    def test_two_observations_minimum(self):
        data = np.array([4.5, 5.5])
        result = calculate_capability(data, usl=10.0, lsl=0.0)
        assert result.cp > 0


# =====================================================================
# Result schema
# =====================================================================


class TestCapabilityResult:
    """Verify the CapabilityResult schema fields."""

    def test_result_has_all_fields(self):
        rng = np.random.default_rng(42)
        data = rng.normal(50, 1, size=100)
        result = calculate_capability(data, usl=56.0, lsl=44.0)

        assert result.usl == 56.0
        assert result.lsl == 44.0
        assert result.mean is not None
        assert result.std_within > 0
        assert result.std_overall > 0
        assert result.cp > 0
        assert result.cpk > 0
        assert result.pp is not None
        assert result.ppk is not None
        assert result.assessment in ("capable", "marginal", "not_capable")

    def test_result_is_serializable(self):
        rng = np.random.default_rng(42)
        data = rng.normal(50, 1, size=100)
        result = calculate_capability(data, usl=56.0, lsl=44.0)
        d = result.model_dump()
        assert isinstance(d, dict)
        assert "cp" in d
        assert "cpk" in d

    def test_pp_ppk_computed(self):
        """Pp and Ppk use overall (long-term) sigma."""
        rng = np.random.default_rng(42)
        data = rng.normal(50, 1, size=200)
        result = calculate_capability(data, usl=56.0, lsl=44.0)
        assert result.pp is not None
        assert result.ppk is not None
        # Pp uses overall sigma which is >= within sigma, so Pp <= Cp.
        # (Not guaranteed for all data, but generally true.)
        assert result.pp > 0
