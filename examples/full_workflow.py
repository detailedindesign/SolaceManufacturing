"""
Full Workflow Example

Demonstrates an end-to-end manufacturing QA workflow:
1. Receive a lot and record it in the traceability system
2. Calculate sampling plan and perform incoming inspection
3. Run SPC on measurement data
4. Track a quality issue through the supplier SCAR process
5. Optionally push everything to SolaceSentry for AI analysis
"""

from datetime import datetime, timezone, timedelta

import numpy as np

from solace_manufacturing.core.database import init_db
from solace_manufacturing.core.config import get_settings
from solace_manufacturing.inspection.service import InspectionService
from solace_manufacturing.inspection.sampling import get_sampling_plan
from solace_manufacturing.spc.charts import IMRChart
from solace_manufacturing.spc.capability import calculate_capability
from solace_manufacturing.supplier.service import SupplierService
from solace_manufacturing.supplier.scar import SCARWorkflow
from solace_manufacturing.traceability.service import TraceabilityService
from solace_manufacturing.traceability.genealogy import LotGenealogy

# Initialize
init_db()
settings = get_settings()

print("=" * 60)
print("  SolaceManufacturing - Full QA Workflow Demo")
print("=" * 60)
print()

# --- Step 1: Register supplier and receive lot ---
print("1. RECEIVING")
print("-" * 40)

supplier_svc = SupplierService()
supplier = supplier_svc.create_supplier(
    name="Steel Solutions Ltd.",
    code="SSL-001",
    contact_name="Karl Mueller",
    contact_email="k.mueller@steelsolutions.example.com",
    category="raw_material",
)

trace_svc = TraceabilityService()
lot = trace_svc.create_lot(
    lot_number="LOT-2024-1001",
    part_number="PN-4140-ROD-20",
    quantity=200,
    unit="pcs",
    supplier_id=supplier.id,
)
print(f"  Received lot {lot.lot_number}: {lot.quantity} {lot.unit} of {lot.part_number}")
print()

# --- Step 2: Sampling plan and incoming inspection ---
print("2. INCOMING INSPECTION")
print("-" * 40)

plan = get_sampling_plan(lot_size=200, aql=1.0, inspection_level="II")
print(f"  Sampling plan: {plan.sample_size} samples from {plan.lot_size} pieces (AQL {plan.aql})")
print(f"  Accept: {plan.accept_number}, Reject: {plan.reject_number}")

insp_svc = InspectionService()
inspection = insp_svc.create_inspection(
    type="incoming",
    part_number=lot.part_number,
    lot_id=lot.lot_number,
    inspector="A. Johnson",
)

# Simulate measurements
np.random.seed(123)
od_measurements = np.random.normal(20.0, 0.015, plan.sample_size)
for i, actual in enumerate(od_measurements):
    insp_svc.record_measurement(
        inspection_id=inspection.id,
        characteristic="Outer Diameter",
        nominal=20.0,
        tolerance_upper=20.05,
        tolerance_lower=19.95,
        actual=round(float(actual), 4),
        unit="mm",
    )

verdict = insp_svc.submit_inspection(inspection.id)
print(f"  Verdict: {verdict.verdict.upper()}")
print(f"  {verdict.in_spec_count}/{verdict.total_measurements} in spec")
print()

# --- Step 3: SPC analysis ---
print("3. SPC ANALYSIS")
print("-" * 40)

chart = IMRChart()
chart.fit(od_measurements)
limits = chart.control_limits()
print(f"  Chart type: I-MR")
print(f"  Center line: {limits.cl:.4f}")
print(f"  UCL: {limits.ucl:.4f}")
print(f"  LCL: {limits.lcl:.4f}")

cap = calculate_capability(od_measurements, usl=20.05, lsl=19.95)
print(f"  Cpk: {cap.cpk:.2f} ({cap.assessment})")
print()

# --- Step 4: Process transformation (traceability) ---
print("4. MANUFACTURING")
print("-" * 40)

output_lot = trace_svc.create_lot(
    lot_number="LOT-2024-2001",
    part_number="ASSY-SHAFT-001",
    quantity=50,
    unit="pcs",
)

genealogy = LotGenealogy()
genealogy.record_transformation(
    input_lot_ids=[lot.id],
    output_lot_id=output_lot.id,
    process_name="CNC Turning + Grinding",
    operator="M. Garcia",
)
print(f"  {lot.lot_number} -> CNC Turning + Grinding -> {output_lot.lot_number}")
print()

# --- Step 5: Check SolaceSentry connection ---
print("5. SOLACESENTRY AI")
print("-" * 40)

if settings.sentry.is_configured:
    print("  SolaceSentry connected! AI analysis would be performed here.")
    print("  - Inspection data synced as Observation")
    print("  - SPC violations evaluated by tribunal")
    print("  - Plain-language explanation generated")
else:
    print("  SolaceSentry not configured (running in offline mode)")
    print("  To enable AI analysis: solace config setup-sentry --api-key sk_prod_xxx")
print()

print("=" * 60)
print("  Workflow complete!")
print("=" * 60)
