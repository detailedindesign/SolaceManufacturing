"""
Purchase Order Translation Example

Demonstrates bilingual supply chain document translation:
1. Create a purchase order
2. Translate it to Mandarin Chinese with manufacturing terminology preservation
3. Render a bilingual document
"""

from solace_manufacturing.translation.service import TranslationService
from solace_manufacturing.translation.glossary import ManufacturingGlossary
from solace_manufacturing.translation.templates.purchase_order import (
    PurchaseOrder,
    PurchaseOrderLine,
    render_bilingual,
)

# Step 1: Create the glossary for EN -> ZH
glossary = ManufacturingGlossary(source_lang="en", target_lang="zh")
print(f"Loaded {len(glossary.list_terms())} manufacturing terms for EN->ZH")
print()

# Step 2: Create a translation service with glossary
service = TranslationService(glossary=glossary)

# Step 3: Demonstrate term protection
text = "The tolerance for the outer diameter is 0.05mm. Please ensure the heat treatment is completed before shipping."
protected, placeholders = glossary.protect_terms(text)
print("Original text:")
print(f"  {text}")
print()
print("Protected text (manufacturing terms replaced with placeholders):")
print(f"  {protected}")
print()
print("Placeholder map:")
for placeholder, translation in placeholders.items():
    print(f"  {placeholder} -> {translation}")
print()

# Step 4: Create a purchase order
po = PurchaseOrder(
    po_number="PO-2024-1234",
    buyer_company="Precision Parts Inc.",
    buyer_contact="Jane Smith, Purchasing Manager",
    supplier_company="Shanghai Metal Works Co., Ltd.",
    supplier_contact="Wei Zhang, Sales Director",
    line_items=[
        PurchaseOrderLine(
            line_number=1,
            part_number="PN-6061-T6-BAR-25",
            description="Aluminum 6061-T6 round bar, 25mm OD, 3m length",
            quantity=500,
            unit="pcs",
            unit_price=12.50,
            delivery_date="2024-04-15",
        ),
        PurchaseOrderLine(
            line_number=2,
            part_number="PN-304SS-SHEET-2",
            description="Stainless steel 304 sheet, 2mm thickness, 1220x2440mm",
            quantity=100,
            unit="sheets",
            unit_price=85.00,
            delivery_date="2024-04-15",
        ),
    ],
    quality_requirements=(
        "All materials must include a material test report (MTR) per EN 10204 3.1. "
        "Certificate of conformance required for each lot. "
        "First article inspection required for new part numbers."
    ),
    shipping_terms="FOB Shanghai, CIF Los Angeles",
    payment_terms="Net 30 from receipt of goods",
    notes="Please ensure heat treatment certification is included with shipment.",
)

print("=== Purchase Order ===")
print(f"PO#: {po.po_number}")
print(f"From: {po.buyer_company}")
print(f"To: {po.supplier_company}")
print(f"Items: {len(po.line_items)}")
print()

# Step 5: Translate individual fields to demonstrate
result = service.translate(
    text=po.quality_requirements,
    source_lang="en",
    target_lang="zh",
)
print("Quality Requirements (translated):")
print(f"  EN: {po.quality_requirements}")
print(f"  ZH: {result.translated_text}")
print(f"  Glossary terms applied: {result.glossary_terms_applied}")
print()

# Step 6: Render bilingual document
print("=== Bilingual Purchase Order ===")
bilingual = render_bilingual(po, service, source_lang="en", target_lang="zh")
print(bilingual)
