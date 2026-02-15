"""Tests for spc/charts.py -- Control chart implementations."""

from __future__ import annotations

import numpy as np
import pytest

from solace_manufacturing.spc.charts import IMRChart, XBarRChart

# =====================================================================
# XBarRChart
# =====================================================================


class TestXBarRChart:
    """Tests for the X-bar and R chart."""

    def _make_stable_data(self, rng: np.random.Generator) -> np.ndarray:
        """Generate stable subgrouped data (25 subgroups of size 5)."""
        return rng.normal(loc=50.0, scale=1.0, size=(25, 5))

    def test_fit_returns_self(self):
        rng = np.random.default_rng(42)
        data = rng.normal(50, 1, size=(20, 5))
        chart = XBarRChart()
        result = chart.fit(data)
        assert result is chart

    def test_control_limits_structure(self):
        rng = np.random.default_rng(42)
        data = self._make_stable_data(rng)
        chart = XBarRChart().fit(data)
        limits = chart.control_limits()
        assert limits.ucl > limits.cl > limits.lcl
        assert limits.ucl_r is not None
        assert limits.cl_r is not None
        assert limits.lcl_r is not None

    def test_center_line_equals_grand_mean(self):
        rng = np.random.default_rng(42)
        data = self._make_stable_data(rng)
        chart = XBarRChart().fit(data)
        limits = chart.control_limits()
        expected_xbarbar = data.mean()
        assert abs(limits.cl - expected_xbarbar) < 1e-10

    def test_r_bar_center_line(self):
        rng = np.random.default_rng(42)
        data = self._make_stable_data(rng)
        chart = XBarRChart().fit(data)
        limits = chart.control_limits()
        ranges = data.max(axis=1) - data.min(axis=1)
        expected_rbar = ranges.mean()
        assert abs(limits.cl_r - expected_rbar) < 1e-10

    def test_control_limits_with_known_data(self):
        """Verify limits against hand calculation for subgroup size 5."""
        # 5 subgroups of size 5, all identical -> R = 0, limits collapse.
        data = np.array(
            [
                [10.0, 10.2, 9.8, 10.1, 9.9],
                [10.1, 10.0, 10.3, 9.7, 10.0],
                [9.9, 10.1, 10.0, 10.2, 9.8],
                [10.0, 9.9, 10.1, 10.0, 10.0],
                [10.2, 9.8, 10.0, 10.1, 9.9],
            ]
        )
        chart = XBarRChart().fit(data)
        limits = chart.control_limits()

        xbarbar = data.mean()
        ranges = data.max(axis=1) - data.min(axis=1)
        rbar = ranges.mean()
        A2 = 0.577  # For n=5

        expected_ucl = xbarbar + A2 * rbar
        expected_lcl = xbarbar - A2 * rbar

        assert abs(limits.ucl - expected_ucl) < 1e-6
        assert abs(limits.lcl - expected_lcl) < 1e-6
        assert abs(limits.cl - xbarbar) < 1e-10

    def test_subgroup_means_property(self):
        data = np.array(
            [
                [10.0, 12.0],
                [14.0, 16.0],
                [18.0, 20.0],
            ]
        )
        chart = XBarRChart().fit(data)
        means = chart.subgroup_means
        np.testing.assert_allclose(means, [11.0, 15.0, 19.0])

    def test_subgroup_ranges_property(self):
        data = np.array(
            [
                [10.0, 12.0],
                [14.0, 16.0],
                [18.0, 20.0],
            ]
        )
        chart = XBarRChart().fit(data)
        ranges = chart.subgroup_ranges
        np.testing.assert_allclose(ranges, [2.0, 2.0, 2.0])

    def test_to_dict_contains_expected_keys(self):
        rng = np.random.default_rng(42)
        data = rng.normal(50, 1, size=(10, 4))
        chart = XBarRChart().fit(data)
        d = chart.to_dict()
        assert d["chart_type"] == "XBarR"
        assert d["subgroup_size"] == 4
        assert d["n_subgroups"] == 10
        assert "x_bar_bar" in d
        assert "r_bar" in d
        assert "subgroup_means" in d
        assert "subgroup_ranges" in d
        assert "control_limits" in d

    def test_d4_d3_for_subgroup_size_2(self):
        """For n=2, D3=0, D4=3.267 -- verify R chart LCL is 0."""
        data = np.array(
            [
                [10.0, 11.0],
                [10.5, 11.5],
                [10.2, 10.8],
            ]
        )
        chart = XBarRChart().fit(data)
        limits = chart.control_limits()
        assert limits.lcl_r == 0.0  # D3 = 0 for n=2

    # ----- Error handling -----

    def test_1d_data_raises(self):
        with pytest.raises(ValueError, match="2-D array"):
            XBarRChart().fit(np.array([1.0, 2.0, 3.0]))

    def test_subgroup_size_too_large_raises(self):
        with pytest.raises(ValueError, match="2-10"):
            XBarRChart().fit(np.ones((5, 11)))

    def test_subgroup_size_one_raises(self):
        with pytest.raises(ValueError, match="2-10"):
            XBarRChart().fit(np.ones((5, 1)))

    def test_single_subgroup_raises(self):
        with pytest.raises(ValueError, match="at least 2"):
            XBarRChart().fit(np.ones((1, 5)))

    def test_control_limits_before_fit_raises(self):
        chart = XBarRChart()
        with pytest.raises(RuntimeError, match="fit"):
            chart.control_limits()

    def test_evaluate_rules_before_fit_raises(self):
        chart = XBarRChart()
        with pytest.raises(RuntimeError, match="fit"):
            chart.evaluate_rules()


# =====================================================================
# IMRChart
# =====================================================================


class TestIMRChart:
    """Tests for the Individuals and Moving Range chart."""

    def test_fit_returns_self(self):
        data = np.array([10.0, 10.5, 10.2, 9.8, 10.1])
        chart = IMRChart()
        result = chart.fit(data)
        assert result is chart

    def test_center_line_equals_mean(self):
        data = np.array([10.0, 10.5, 10.2, 9.8, 10.1])
        chart = IMRChart().fit(data)
        limits = chart.control_limits()
        assert abs(limits.cl - np.mean(data)) < 1e-10

    def test_control_limits_with_known_data(self):
        """Verify limits against hand calculation."""
        data = np.array([10.0, 10.5, 10.2, 9.8, 10.1])
        chart = IMRChart().fit(data)
        limits = chart.control_limits()

        xbar = np.mean(data)
        mr = np.abs(np.diff(data))
        mrbar = np.mean(mr)
        E2 = 2.660

        expected_ucl = xbar + E2 * mrbar
        expected_lcl = xbar - E2 * mrbar

        assert abs(limits.ucl - expected_ucl) < 1e-6
        assert abs(limits.lcl - expected_lcl) < 1e-6

    def test_mr_control_limits(self):
        data = np.array([10.0, 10.5, 10.2, 9.8, 10.1])
        chart = IMRChart().fit(data)
        limits = chart.control_limits()

        mr = np.abs(np.diff(data))
        mrbar = np.mean(mr)
        D4 = 3.267

        assert abs(limits.ucl_r - D4 * mrbar) < 1e-6
        assert limits.lcl_r == 0.0  # D3 = 0 for span 2

    def test_moving_ranges_property(self):
        data = np.array([10.0, 12.0, 11.0, 13.0])
        chart = IMRChart().fit(data)
        mr = chart.moving_ranges
        np.testing.assert_allclose(mr, [2.0, 1.0, 2.0])

    def test_individuals_property(self):
        data = [10.0, 12.0, 11.0]
        chart = IMRChart().fit(data)
        np.testing.assert_allclose(chart.individuals, data)

    def test_to_dict_contains_expected_keys(self):
        data = np.array([10.0, 10.5, 10.2, 9.8, 10.1])
        chart = IMRChart().fit(data)
        d = chart.to_dict()
        assert d["chart_type"] == "IMR"
        assert d["n_observations"] == 5
        assert "x_bar" in d
        assert "mr_bar" in d
        assert "individuals" in d
        assert "moving_ranges" in d
        assert "control_limits" in d

    def test_constant_data_produces_zero_range(self):
        data = np.array([5.0, 5.0, 5.0, 5.0, 5.0])
        chart = IMRChart().fit(data)
        limits = chart.control_limits()
        # With zero variation, UCL should equal CL which equals LCL.
        assert limits.ucl == limits.cl == limits.lcl

    def test_2d_input_flattened(self):
        """IMRChart should accept 2-D input and ravel it."""
        data_1d = np.array([1.0, 2.0, 3.0, 4.0])
        data_2d = data_1d.reshape(2, 2)
        chart_1d = IMRChart().fit(data_1d)
        chart_2d = IMRChart().fit(data_2d)
        assert chart_1d.control_limits().cl == chart_2d.control_limits().cl

    # ----- Error handling -----

    def test_single_observation_raises(self):
        with pytest.raises(ValueError, match="at least 2"):
            IMRChart().fit(np.array([10.0]))

    def test_empty_data_raises(self):
        with pytest.raises(ValueError, match="at least 2"):
            IMRChart().fit(np.array([]))

    def test_control_limits_before_fit_raises(self):
        chart = IMRChart()
        with pytest.raises(RuntimeError, match="fit"):
            chart.control_limits()

    def test_to_dict_before_fit_raises(self):
        chart = IMRChart()
        with pytest.raises(RuntimeError, match="fit"):
            chart.to_dict()


# =====================================================================
# Control limit mathematical properties
# =====================================================================


class TestControlLimitProperties:
    """Cross-cutting properties that should hold for any chart type."""

    def test_xbar_ucl_greater_than_lcl(self):
        rng = np.random.default_rng(99)
        data = rng.normal(100, 5, size=(30, 5))
        chart = XBarRChart().fit(data)
        limits = chart.control_limits()
        assert limits.ucl > limits.lcl

    def test_imr_ucl_greater_than_lcl_with_variation(self):
        rng = np.random.default_rng(99)
        data = rng.normal(100, 5, size=30)
        chart = IMRChart().fit(data)
        limits = chart.control_limits()
        assert limits.ucl > limits.lcl

    def test_xbar_limits_symmetric_around_center(self):
        rng = np.random.default_rng(42)
        data = rng.normal(50, 2, size=(20, 5))
        chart = XBarRChart().fit(data)
        limits = chart.control_limits()
        upper_dist = limits.ucl - limits.cl
        lower_dist = limits.cl - limits.lcl
        assert abs(upper_dist - lower_dist) < 1e-10

    def test_imr_limits_symmetric_around_center(self):
        data = np.array([10.0, 10.5, 10.2, 9.8, 10.1, 10.3, 9.9])
        chart = IMRChart().fit(data)
        limits = chart.control_limits()
        upper_dist = limits.ucl - limits.cl
        lower_dist = limits.cl - limits.lcl
        assert abs(upper_dist - lower_dist) < 1e-10
