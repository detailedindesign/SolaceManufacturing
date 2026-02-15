"""
Automotive SPC Example

Demonstrates Statistical Process Control for an automotive CNC machining operation:
1. Generate an X-bar R control chart from subgrouped measurement data
2. Evaluate Western Electric and Nelson rules
3. Calculate process capability (Cp, Cpk)
"""

import numpy as np

from solace_manufacturing.spc.charts import XBarRChart
from solace_manufacturing.spc.rules import evaluate_western_electric
from solace_manufacturing.spc.capability import calculate_capability
from solace_manufacturing.spc.export import render_chart_terminal

# Simulated measurement data: 25 subgroups of 5 measurements each
# Bore diameter specification: 50.00 +/- 0.05 mm (USL=50.05, LSL=49.95)
np.random.seed(42)
data = np.random.normal(loc=50.002, scale=0.012, size=(25, 5))

# Introduce a process shift in the last 5 subgroups
data[20:] += 0.015

# Step 1: Create X-bar R chart
chart = XBarRChart()
chart.fit(data)
limits = chart.control_limits()

print("=== X-bar R Control Chart ===")
print(f"Grand Mean (X-bar-bar): {limits.cl:.4f}")
print(f"UCL: {limits.ucl:.4f}")
print(f"LCL: {limits.lcl:.4f}")
print(f"R-bar: {limits.cl_r:.4f}")
print(f"UCL_R: {limits.ucl_r:.4f}")
print(f"LCL_R: {limits.lcl_r:.4f}")
print()

# Step 2: Render chart in terminal
print(render_chart_terminal(chart))
print()

# Step 3: Check for rule violations
subgroup_means = data.mean(axis=1)
violations = evaluate_western_electric(subgroup_means, limits.cl, limits.ucl, limits.lcl)
if violations:
    print("=== Rule Violations Detected ===")
    for v in violations:
        print(f"  [{v.severity.upper()}] {v.rule_name}: {v.rule_description}")
        print(f"    Points: {v.points}")
else:
    print("No rule violations detected.")
print()

# Step 4: Calculate process capability
USL = 50.05
LSL = 49.95
all_data = data.flatten()
cap = calculate_capability(all_data, usl=USL, lsl=LSL, subgroup_size=5)

print("=== Process Capability ===")
print(f"Cp:  {cap.cp:.3f}")
print(f"Cpk: {cap.cpk:.3f}")
print(f"Assessment: {cap.assessment}")
print(f"Mean: {cap.mean:.4f}")
print(f"Sigma (within): {cap.std_within:.4f}")
if cap.pp is not None:
    print(f"Pp:  {cap.pp:.3f}")
if cap.ppk is not None:
    print(f"Ppk: {cap.ppk:.3f}")
