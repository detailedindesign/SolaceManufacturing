"""Purchase Order document template with bilingual rendering.

Defines the :class:`PurchaseOrder` Pydantic model and a
:func:`render_bilingual` function that produces a side-by-side
bilingual purchase order document suitable for international
supply-chain communication.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from solace_manufacturing.translation.service import TranslationService


class PurchaseOrderLine(BaseModel):
    """A single line item within a purchase order.

    Attributes
    ----------
    line_number:
        Sequential line number.
    part_number:
        Manufacturer or internal part number.
    description:
        Free-text description of the item.
    quantity:
        Ordered quantity.
    unit:
        Unit of measure (e.g. ``pcs``, ``kg``, ``m``).
    unit_price:
        Price per unit in the PO currency.
    delivery_date:
        Requested delivery date (ISO 8601 string).
    """

    line_number: int
    part_number: str
    description: str
    quantity: float
    unit: str
    unit_price: float
    delivery_date: str


class PurchaseOrder(BaseModel):
    """Complete purchase order document.

    Attributes
    ----------
    po_number:
        Unique purchase order identifier.
    buyer_company:
        Name of the buying organisation.
    buyer_contact:
        Name of the buyer's contact person.
    supplier_company:
        Name of the supplying organisation.
    supplier_contact:
        Name of the supplier's contact person.
    line_items:
        List of ordered line items.
    quality_requirements:
        Quality / inspection requirements text.
    shipping_terms:
        Shipping and delivery terms (e.g. Incoterms).
    payment_terms:
        Payment terms description.
    notes:
        Additional free-text notes.
    """

    po_number: str
    buyer_company: str
    buyer_contact: str
    supplier_company: str
    supplier_contact: str
    line_items: list[PurchaseOrderLine]
    quality_requirements: str
    shipping_terms: str
    payment_terms: str
    notes: str = ""


def render_bilingual(
    po: PurchaseOrder,
    translation_service: TranslationService,
    source_lang: str,
    target_lang: str,
) -> str:
    """Render a bilingual purchase order document.

    Produces a plain-text document where each section shows the
    original text followed by its translation, making it suitable for
    cross-border procurement communication.

    Parameters
    ----------
    po:
        The purchase order to render.
    translation_service:
        An initialised :class:`TranslationService` instance.
    source_lang:
        ISO 639-1 code of the source language.
    target_lang:
        ISO 639-1 code of the target language.

    Returns
    -------
    str
        The rendered bilingual document as plain text.
    """

    def _t(text: str) -> str:
        """Translate a text string, returning the translated text."""
        if not text.strip():
            return text
        result = translation_service.translate(
            text, source_lang, target_lang, document_type="purchase_order"
        )
        return result.translated_text

    separator = "=" * 72
    thin_sep = "-" * 72

    lines: list[str] = []

    # Header
    lines.append(separator)
    lines.append(f"PURCHASE ORDER / {_t('PURCHASE ORDER')}")
    lines.append(separator)
    lines.append("")

    # PO Number
    lines.append(f"PO Number / {_t('PO Number')}: {po.po_number}")
    lines.append("")

    # Buyer
    lines.append(thin_sep)
    lines.append(f"BUYER / {_t('BUYER')}")
    lines.append(thin_sep)
    lines.append(f"  Company / {_t('Company')}: {po.buyer_company}")
    lines.append(f"  Contact / {_t('Contact')}: {po.buyer_contact}")
    lines.append("")

    # Supplier
    lines.append(thin_sep)
    lines.append(f"SUPPLIER / {_t('SUPPLIER')}")
    lines.append(thin_sep)
    lines.append(f"  Company / {_t('Company')}: {po.supplier_company}")
    lines.append(f"  Contact / {_t('Contact')}: {po.supplier_contact}")
    lines.append("")

    # Line Items
    lines.append(thin_sep)
    lines.append(f"LINE ITEMS / {_t('LINE ITEMS')}")
    lines.append(thin_sep)

    for item in po.line_items:
        lines.append(f"  Line {item.line_number}:")
        lines.append(f"    Part Number / {_t('Part Number')}: {item.part_number}")
        lines.append(f"    Description / {_t('Description')}:")
        lines.append(f"      [{source_lang.upper()}] {item.description}")
        lines.append(f"      [{target_lang.upper()}] {_t(item.description)}")
        lines.append(f"    Quantity / {_t('Quantity')}: {item.quantity} {item.unit}")
        lines.append(f"    Unit Price / {_t('Unit Price')}: {item.unit_price:.2f}")
        lines.append(f"    Delivery Date / {_t('Delivery Date')}: {item.delivery_date}")
        lines.append("")

    # Quality Requirements
    lines.append(thin_sep)
    lines.append(f"QUALITY REQUIREMENTS / {_t('QUALITY REQUIREMENTS')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {po.quality_requirements}")
    lines.append(f"  [{target_lang.upper()}] {_t(po.quality_requirements)}")
    lines.append("")

    # Shipping Terms
    lines.append(thin_sep)
    lines.append(f"SHIPPING TERMS / {_t('SHIPPING TERMS')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {po.shipping_terms}")
    lines.append(f"  [{target_lang.upper()}] {_t(po.shipping_terms)}")
    lines.append("")

    # Payment Terms
    lines.append(thin_sep)
    lines.append(f"PAYMENT TERMS / {_t('PAYMENT TERMS')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {po.payment_terms}")
    lines.append(f"  [{target_lang.upper()}] {_t(po.payment_terms)}")
    lines.append("")

    # Notes
    if po.notes.strip():
        lines.append(thin_sep)
        lines.append(f"NOTES / {_t('NOTES')}")
        lines.append(thin_sep)
        lines.append(f"  [{source_lang.upper()}] {po.notes}")
        lines.append(f"  [{target_lang.upper()}] {_t(po.notes)}")
        lines.append("")

    lines.append(separator)

    return "\n".join(lines)
