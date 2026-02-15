"""
Supplier Scorecard Example

Demonstrates supplier management:
1. Register a supplier
2. Calculate a weighted scorecard
3. Create a SCAR and advance through the 8D workflow
"""

from datetime import datetime, timezone, timedelta

from solace_manufacturing.core.database import init_db
from solace_manufacturing.supplier.service import SupplierService
from solace_manufacturing.supplier.scoring import SupplierScorecard
from solace_manufacturing.supplier.scar import SCARWorkflow

# Initialize database
init_db()

# Step 1: Register suppliers
supplier_svc = SupplierService()

supplier = supplier_svc.create_supplier(
    name="Pacific Metal Supply Co.",
    code="PMS-001",
    contact_name="Wei Zhang",
    contact_email="wzhang@pacificmetal.example.com",
    category="raw_material",
)
print(f"Registered supplier: {supplier.name} ({supplier.code})")

# Step 2: Calculate scorecard
scorecard = SupplierScorecard()

now = datetime.now(timezone.utc)
score = scorecard.calculate_score(
    supplier_id=supplier.id,
    quality_score=85.0,       # Based on incoming inspection pass rate
    delivery_score=92.0,      # On-time delivery percentage
    cost_score=78.0,          # Price competitiveness
    responsiveness_score=70.0, # Average response time to inquiries
    period_start=now - timedelta(days=30),
    period_end=now,
)

print(f"\nSupplier Scorecard: {score.supplier_name}")
print(f"  Quality (40%):        {score.quality_score:.1f}")
print(f"  Delivery (25%):       {score.delivery_score:.1f}")
print(f"  Cost (20%):           {score.cost_score:.1f}")
print(f"  Responsiveness (15%): {score.responsiveness_score:.1f}")
print(f"  Overall Score:        {score.overall_score:.1f}")
print(f"  Grade:                {score.grade}")

# Step 3: Create a SCAR for a quality issue
scar_workflow = SCARWorkflow()

scar = scar_workflow.create_scar(
    supplier_id=supplier.id,
    title="Aluminum bar stock out of dimensional tolerance",
    description="Lot LOT-2024-0847: 3 of 12 sampled pieces exceeded upper tolerance for OD. "
    "Measured values: 25.42mm, 25.38mm, 25.41mm (spec max: 25.10mm).",
    severity="major",
    initiated_by="J. Smith",
    due_date=now + timedelta(days=30),
)
print(f"\nSCAR Created: {scar.id}")
print(f"  Title: {scar.title}")
print(f"  Status: {scar.status}")

# Step 4: Advance through 8D steps
steps = [
    ("Team formed: Quality Engineer (L. Chen), Supplier QA (W. Zhang), Process Engineer (M. Garcia)", None),
    ("Immediate containment: 100% inspection of remaining lot. Quarantine all uninspected material.", None),
    ("Root cause: Supplier's turning center collet was worn, causing inconsistent clamping pressure leading to oversized OD.", None),
    ("Corrective action: Supplier replaced collet and implemented collet wear tracking with 500-piece replacement interval.", None),
    ("Verification: Next 3 lots passed incoming inspection with all measurements within tolerance.", None),
    ("Preventive action: Added collet condition check to supplier's daily startup checklist. Updated supplier audit to include tooling maintenance records.", None),
]

for step_content, evidence in steps:
    scar = scar_workflow.advance_scar(
        scar_id=scar.id,
        step_content=step_content,
        evidence_path=evidence,
        completed_by="L. Chen",
    )
    print(f"  -> Advanced to: {scar.status}")

print(f"\nSCAR {scar.id} completed successfully.")
print(f"  Final status: {scar.status}")
print(f"  Closed at: {scar.closed_at}")
