"""Supplier service -- CRUD operations for supplier records."""

from __future__ import annotations

from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import Supplier
from solace_manufacturing.core.schemas import SupplierCreate
from solace_manufacturing.supplier.schemas import SupplierDetail


def _supplier_to_detail(supplier: Supplier) -> SupplierDetail:
    """Convert a Supplier ORM instance to a SupplierDetail schema."""
    return SupplierDetail(
        id=supplier.id,
        name=supplier.name,
        code=supplier.code,
        contact_name=supplier.contact_name,
        contact_email=supplier.contact_email,
        category=supplier.category,
        status=supplier.status,
        created_at=supplier.created_at,
    )


class SupplierService:
    """High-level service for managing supplier records.

    All database access goes through ``get_session()`` so callers never
    touch SQLAlchemy directly.
    """

    # Valid supplier statuses matching the SQLAlchemy enum
    VALID_STATUSES = {"active", "probation", "suspended", "disqualified"}

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    def create_supplier(
        self,
        name: str,
        code: str,
        contact_name: str = "",
        contact_email: str = "",
        category: str = "",
    ) -> SupplierDetail:
        """Create a new supplier and persist it.

        Parameters
        ----------
        name:
            Display name for the supplier.
        code:
            Unique supplier code (e.g. ``"SUP-001"``).
        contact_name:
            Primary contact person at the supplier.
        contact_email:
            Email address for the primary contact.
        category:
            Supplier category (e.g. ``"raw_materials"``, ``"components"``).

        Returns
        -------
        SupplierDetail
            The newly created supplier record.
        """
        # Validate through the shared create schema
        create_data = SupplierCreate(
            name=name,
            code=code,
            contact_name=contact_name,
            contact_email=contact_email,
            category=category,
        )

        with get_session() as session:
            supplier = Supplier(
                name=create_data.name,
                code=create_data.code,
                contact_name=create_data.contact_name,
                contact_email=create_data.contact_email,
                category=create_data.category,
            )
            session.add(supplier)
            session.flush()
            detail = _supplier_to_detail(supplier)

        return detail

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def get_supplier(self, supplier_id: str) -> SupplierDetail:
        """Fetch a single supplier by its ID.

        Raises
        ------
        ValueError
            If the supplier does not exist.
        """
        with get_session() as session:
            supplier = session.get(Supplier, supplier_id)
            if supplier is None:
                raise ValueError(f"Supplier '{supplier_id}' not found.")
            detail = _supplier_to_detail(supplier)

        return detail

    # ------------------------------------------------------------------
    # List
    # ------------------------------------------------------------------

    def list_suppliers(
        self,
        status_filter: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[SupplierDetail]:
        """Return a paginated list of suppliers with optional status filter.

        Parameters
        ----------
        status_filter:
            If provided, only return suppliers with this status
            (``"active"``, ``"probation"``, ``"suspended"``, ``"disqualified"``).
        limit:
            Maximum number of records to return (default 50).
        offset:
            Number of records to skip (for pagination).
        """
        with get_session() as session:
            query = session.query(Supplier)

            if status_filter is not None:
                if status_filter not in self.VALID_STATUSES:
                    raise ValueError(
                        f"Invalid status filter '{status_filter}'. "
                        f"Must be one of {sorted(self.VALID_STATUSES)}."
                    )
                query = query.filter(Supplier.status == status_filter)

            query = query.order_by(Supplier.created_at.desc())
            suppliers = query.offset(offset).limit(limit).all()
            details = [_supplier_to_detail(s) for s in suppliers]

        return details

    # ------------------------------------------------------------------
    # Update status
    # ------------------------------------------------------------------

    def update_status(self, supplier_id: str, new_status: str) -> SupplierDetail:
        """Update the status of an existing supplier.

        Parameters
        ----------
        supplier_id:
            ID of the supplier to update.
        new_status:
            Target status. Must be one of ``"active"``, ``"probation"``,
            ``"suspended"``, or ``"disqualified"``.

        Returns
        -------
        SupplierDetail
            The updated supplier record.

        Raises
        ------
        ValueError
            If the supplier does not exist or the status is invalid.
        """
        if new_status not in self.VALID_STATUSES:
            raise ValueError(
                f"Invalid status '{new_status}'. Must be one of {sorted(self.VALID_STATUSES)}."
            )

        with get_session() as session:
            supplier = session.get(Supplier, supplier_id)
            if supplier is None:
                raise ValueError(f"Supplier '{supplier_id}' not found.")

            supplier.status = new_status
            session.flush()
            detail = _supplier_to_detail(supplier)

        return detail
