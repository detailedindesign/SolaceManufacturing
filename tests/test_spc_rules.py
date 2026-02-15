"""Tests for spc/rules.py -- Western Electric rules detection."""

from __future__ import annotations

import numpy as np

from solace_manufacturing.spc.rules import evaluate_western_electric

# =====================================================================
# Helper: build data with a known center/limits structure
# =====================================================================
#
# We use cl=0, ucl=3, lcl=-3 so that:
#   1-sigma zone: -1 to +1
#   2-sigma zone: -2 to +2
#   3-sigma zone: -3 to +3


CL = 0.0
UCL = 3.0
LCL = -3.0


# =====================================================================
# Rule 1: Any single point beyond 3-sigma
# =====================================================================


class TestWERule1:
    """WE Rule 1: 1 point beyond +/- 3-sigma."""

    def test_no_violation_within_limits(self):
        data = np.array([0.0, 1.0, -1.0, 2.0, -2.0, 0.5])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule1_violations = [v for v in violations if v.rule_name == "WE Rule 1"]
        assert len(rule1_violations) == 0

    def test_single_point_above_ucl(self):
        data = np.array([0.0, 1.0, 0.0, 3.5, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule1_violations = [v for v in violations if v.rule_name == "WE Rule 1"]
        assert len(rule1_violations) == 1
        assert 3 in rule1_violations[0].points

    def test_single_point_below_lcl(self):
        data = np.array([0.0, 0.0, -3.5, 0.0, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule1_violations = [v for v in violations if v.rule_name == "WE Rule 1"]
        assert len(rule1_violations) == 1
        assert 2 in rule1_violations[0].points

    def test_multiple_points_beyond_limits(self):
        data = np.array([3.5, 0.0, -3.5, 0.0, 4.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule1_violations = [v for v in violations if v.rule_name == "WE Rule 1"]
        assert len(rule1_violations) == 1
        assert set(rule1_violations[0].points) == {0, 2, 4}

    def test_point_exactly_on_ucl_not_violation(self):
        # Points exactly on the limit are NOT beyond it.
        data = np.array([0.0, 3.0, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule1_violations = [v for v in violations if v.rule_name == "WE Rule 1"]
        assert len(rule1_violations) == 0

    def test_rule1_severity_is_violation(self):
        data = np.array([0.0, 4.0, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule1_violations = [v for v in violations if v.rule_name == "WE Rule 1"]
        assert rule1_violations[0].severity == "violation"


# =====================================================================
# Rule 2: 2 of 3 consecutive points beyond 2-sigma (same side)
# =====================================================================


class TestWERule2:
    """WE Rule 2: 2 of 3 consecutive points beyond 2-sigma on same side."""

    def test_no_violation_normal_data(self):
        data = np.array([0.0, 0.5, -0.5, 0.3, -0.3, 0.1])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule2_violations = [v for v in violations if v.rule_name == "WE Rule 2"]
        assert len(rule2_violations) == 0

    def test_two_of_three_above_2sigma(self):
        # Points at indices 1,2,3: two beyond +2 on the upper side.
        data = np.array([0.0, 2.5, 0.0, 2.5, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule2_violations = [v for v in violations if v.rule_name == "WE Rule 2"]
        assert len(rule2_violations) == 1
        # Both points beyond 2-sigma should be flagged.
        assert 1 in rule2_violations[0].points
        assert 3 in rule2_violations[0].points

    def test_two_of_three_below_minus_2sigma(self):
        data = np.array([0.0, -2.5, -2.5, 0.0, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule2_violations = [v for v in violations if v.rule_name == "WE Rule 2"]
        assert len(rule2_violations) == 1

    def test_opposite_sides_no_violation(self):
        # Two points beyond 2-sigma but on opposite sides -> no rule 2.
        data = np.array([0.0, 2.5, -2.5, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule2_violations = [v for v in violations if v.rule_name == "WE Rule 2"]
        assert len(rule2_violations) == 0


# =====================================================================
# Rule 3: 4 of 5 consecutive points beyond 1-sigma (same side)
# =====================================================================


class TestWERule3:
    """WE Rule 3: 4 of 5 consecutive points beyond 1-sigma on same side."""

    def test_no_violation_normal_data(self):
        data = np.array([0.0, 0.5, -0.5, 0.3, -0.3, 0.1, -0.1])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule3_violations = [v for v in violations if v.rule_name == "WE Rule 3"]
        assert len(rule3_violations) == 0

    def test_four_of_five_above_1sigma(self):
        # 5 consecutive: 4 above +1, 1 below +1.
        data = np.array([0.0, 1.5, 1.5, 0.5, 1.5, 1.5, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule3_violations = [v for v in violations if v.rule_name == "WE Rule 3"]
        assert len(rule3_violations) == 1

    def test_four_of_five_below_minus_1sigma(self):
        data = np.array([0.0, -1.5, -1.5, -1.5, -0.5, -1.5, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule3_violations = [v for v in violations if v.rule_name == "WE Rule 3"]
        assert len(rule3_violations) == 1


# =====================================================================
# Rule 4: 8 consecutive points on the same side of center line
# =====================================================================


class TestWERule4:
    """WE Rule 4: 8 consecutive points on same side of center line."""

    def test_no_violation_alternating(self):
        data = np.array([0.5, -0.5, 0.5, -0.5, 0.5, -0.5, 0.5, -0.5])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule4_violations = [v for v in violations if v.rule_name == "WE Rule 4"]
        assert len(rule4_violations) == 0

    def test_eight_above_center(self):
        data = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule4_violations = [v for v in violations if v.rule_name == "WE Rule 4"]
        assert len(rule4_violations) == 1
        assert len(rule4_violations[0].points) == 8

    def test_eight_below_center(self):
        data = np.array([-0.1, -0.2, -0.3, -0.4, -0.5, -0.6, -0.7, -0.8])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule4_violations = [v for v in violations if v.rule_name == "WE Rule 4"]
        assert len(rule4_violations) == 1

    def test_seven_consecutive_no_violation(self):
        data = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, -0.1])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule4_violations = [v for v in violations if v.rule_name == "WE Rule 4"]
        assert len(rule4_violations) == 0

    def test_nine_above_center_includes_all(self):
        data = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule4_violations = [v for v in violations if v.rule_name == "WE Rule 4"]
        assert len(rule4_violations) == 1
        # All 9 points should be flagged (two overlapping windows of 8).
        assert len(rule4_violations[0].points) == 9


# =====================================================================
# Combined violations
# =====================================================================


class TestCombinedViolations:
    """Data that triggers multiple rules simultaneously."""

    def test_data_with_no_violations(self):
        # Stable process, all values within 1-sigma.
        data = np.array([0.1, -0.1, 0.2, -0.2, 0.1, -0.1, 0.2, -0.2])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        assert len(violations) == 0

    def test_point_beyond_3sigma_triggers_rule1_and_possibly_rule2(self):
        # A point at 3.5 is beyond 3-sigma (rule 1) and beyond 2-sigma.
        data = np.array([0.0, 0.0, 3.5, 0.0, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        rule_names = {v.rule_name for v in violations}
        assert "WE Rule 1" in rule_names


# =====================================================================
# Return type verification
# =====================================================================


class TestReturnType:
    """Verify the RuleViolation schema."""

    def test_returns_list(self):
        data = np.array([0.0, 1.0, 0.0])
        result = evaluate_western_electric(data, CL, UCL, LCL)
        assert isinstance(result, list)

    def test_violation_has_expected_fields(self):
        data = np.array([0.0, 4.0, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        assert len(violations) >= 1
        v = violations[0]
        assert hasattr(v, "rule_name")
        assert hasattr(v, "rule_description")
        assert hasattr(v, "points")
        assert hasattr(v, "severity")
        assert isinstance(v.points, list)

    def test_empty_data_short_sequence(self):
        """Very short sequences should not crash."""
        data = np.array([0.0, 0.0])
        violations = evaluate_western_electric(data, CL, UCL, LCL)
        assert isinstance(violations, list)
