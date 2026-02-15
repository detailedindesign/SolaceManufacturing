"""
SolaceManufacturing Quick Start Example

This script demonstrates the core workflow:
1. Record an incoming inspection with measurements
2. Calculate an AQL sampling plan
3. Submit the inspection and get a verdict
4. Optionally sync to SolaceSentry for AI analysis
"""

from solace_manufacturing.core.database import init_db
from solace_manufacturing.inspection.service import InspectionService
from solace_manufacturing.inspection.sampling import get_sampling_plan

# Initialize the database (first time only)
init_db()

# Create the inspection service
inspection_svc = InspectionService()

# Step 1: Calculate the right sample size for your lot
plan = get_sampling_plan(lot_size=500, aql=1.0, inspection_level="II")
print(f"Lot size: {plan.lot_size}")
print(f"AQL: {plan.aql}")
print(f"Sample size code: {plan.sample_size_code}")
print(f"Sample size: {plan.sample_size} pieces")
print(f"Accept: {plan.accept_number}, Reject: {plan.reject_number}")
print()

# Step 2: Start an incoming inspection
record = inspection_svc.create_inspection(
    type="incoming",
    part_number="PN-6061-T6-BAR",
    lot_id="LOT-2024-0847",
    inspector="J. Smith",
    notes="Aluminum 6061-T6 bar stock from Supplier ABC",
)
print(f"Inspection started: {record.id}")

# Step 3: Record measurements
measurements = [
    ("Outer Diameter", 25.0, 25.1, 24.9, 25.03),
    ("Outer Diameter", 25.0, 25.1, 24.9, 25.05),
    ("Outer Diameter", 25.0, 25.1, 24.9, 24.98),
    ("Outer Diameter", 25.0, 25.1, 24.9, 25.42),  # Out of spec!
    ("Outer Diameter", 25.0, 25.1, 24.9, 25.01),
    ("Length", 100.0, 100.5, 99.5, 100.2),
    ("Length", 100.0, 100.5, 99.5, 99.8),
    ("Length", 100.0, 100.5, 99.5, 100.1),
]

for char, nominal, upper, lower, actual in measurements:
    result = inspection_svc.record_measurement(
        inspection_id=record.id,
        characteristic=char,
        nominal=nominal,
        tolerance_upper=upper,
        tolerance_lower=lower,
        actual=actual,
        unit="mm",
    )
    status = "PASS" if result.in_spec else "FAIL"
    print(f"  {char}: {actual} [{lower}-{upper}] -> {status}")

print()

# Step 4: Submit and get verdict
verdict = inspection_svc.submit_inspection(record.id)
print(f"Verdict: {verdict.verdict.upper()}")
print(f"In spec: {verdict.in_spec_count}/{verdict.total_measurements}")
print(f"Out of spec: {verdict.out_of_spec_count}")
print(f"Worst deviation: {verdict.worst_deviation_pct:.1f}% on {verdict.worst_characteristic}")
