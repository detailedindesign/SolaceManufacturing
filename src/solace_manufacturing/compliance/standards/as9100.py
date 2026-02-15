"""AS9100 Rev D (based on ISO 9001:2015) aerospace-specific additions.

AS9100 Rev D incorporates all of ISO 9001:2015 and adds aerospace,
space, and defense industry-specific requirements.  This module
defines only the *additional* clauses and augmented requirements that
go beyond the base ISO 9001:2015 standard.

Use :func:`get_full_standard` to obtain a merged dictionary that
combines ISO 9001:2015 clauses with AS9100 Rev D additions.
"""

from __future__ import annotations

import copy
from typing import Any

from solace_manufacturing.compliance.standards.iso9001 import ISO9001_CLAUSES

AS9100_ADDITIONS: dict[str, Any] = {
    "4.4.1": {
        "title": "Quality management system and its processes — AS9100 additions",
        "requirements": [
            "Address product safety when determining QMS processes",
            ("Ensure process performance is evaluated including on-time delivery performance"),
            "Prevent counterfeit parts from being included in products delivered",
        ],
        "evidence_types": [
            "product_safety_plan",
            "counterfeit_parts_prevention_plan",
            "on_time_delivery_records",
        ],
    },
    "7.1.3": {
        "title": "Infrastructure — AS9100 additions",
        "requirements": [
            (
                "Maintain infrastructure including buildings,"
                " workspaces, utilities, equipment,"
                " and supporting services"
            ),
            "Establish a planned preventive maintenance program for key production equipment",
        ],
        "evidence_types": [
            "preventive_maintenance_program",
            "equipment_maintenance_records",
        ],
    },
    "7.2.1": {
        "title": "Competence — AS9100 additions",
        "requirements": [
            (
                "Establish and maintain a process for identifying"
                " competence needs including awareness"
                " requirements"
            ),
            (
                "Ensure competence of personnel performing"
                " special processes, NDT, or other"
                " critical tasks"
            ),
        ],
        "evidence_types": [
            "special_process_qualifications",
            "ndt_certifications",
            "competence_assessment_records",
        ],
    },
    "7.5.3.2": {
        "title": "Documented information control — AS9100 additions",
        "requirements": [
            (
                "Define a process for timely review,"
                " distribution, and implementation of all"
                " applicable customer and regulatory standards"
                " and specification changes"
            ),
            "Maintain records of changes and revision dates for customer-origin documents",
        ],
        "evidence_types": [
            "specification_change_log",
            "customer_document_register",
        ],
    },
    "8.1.1": {
        "title": "Operational risk management",
        "requirements": [
            (
                "Plan and implement a process for operational"
                " risk management throughout product"
                " realization"
            ),
            "Assign responsibilities for operational risk management",
            "Define risk criteria including acceptance levels and risk-mitigation actions",
            "Identify, assess, and communicate risks throughout product realization",
            (
                "Identify, implement, and manage"
                " risk-mitigation actions that reduce risk"
                " to acceptable levels"
            ),
            "Accept residual risks on a risk-by-risk basis before product delivery",
        ],
        "evidence_types": [
            "operational_risk_register",
            "risk_mitigation_plans",
            "risk_acceptance_records",
        ],
    },
    "8.1.2": {
        "title": "Configuration management",
        "requirements": [
            "Establish a configuration management process appropriate to the product",
            (
                "Configuration management shall include"
                " configuration planning, identification,"
                " change control, and status accounting"
            ),
            (
                "Ensure configuration of product is known"
                " and documented for as-designed and"
                " as-built states"
            ),
        ],
        "evidence_types": [
            "configuration_management_plan",
            "configuration_item_records",
            "as_built_records",
        ],
    },
    "8.1.3": {
        "title": "Product safety",
        "requirements": [
            "Manage product safety during design, manufacture, and maintenance",
            (
                "Assess risks related to product safety and"
                " take actions to reduce them to acceptable"
                " levels"
            ),
            ("Report product safety events to customers, authorities, and the organization"),
            "Ensure persons involved are competent in product safety requirements",
        ],
        "evidence_types": [
            "product_safety_assessments",
            "product_safety_event_reports",
            "safety_critical_item_list",
        ],
    },
    "8.1.4": {
        "title": "Prevention of counterfeit parts",
        "requirements": [
            "Implement a process for prevention, detection, and reporting of counterfeit parts",
            "Train persons in awareness and prevention of counterfeit parts",
            "Source parts from authorized or approved suppliers only",
            (
                "Implement controls to ensure authenticity"
                " of components including test and"
                " inspection"
            ),
            "Report detected or suspected counterfeit parts to the customer and authorities",
            (
                "Control quarantine and disposition of"
                " counterfeit parts to prevent re-entry"
                " into the supply chain"
            ),
        ],
        "evidence_types": [
            "counterfeit_parts_procedure",
            "authorized_distributor_list",
            "component_authentication_records",
            "counterfeit_report_records",
        ],
    },
    "8.4.1": {
        "title": "External provider control — AS9100 additions",
        "requirements": [
            "Implement a process for approval of external providers",
            "Define criteria for selecting, monitoring, and re-evaluating external providers",
            (
                "Periodically review external provider"
                " performance and take appropriate action"
                " for non-conforming providers"
            ),
            ("Maintain a register of approved external providers including scope of approval"),
            (
                "Verify purchased product at appropriate"
                " stages using inspection, test, or other"
                " verification activities"
            ),
            (
                "Ensure right of access for the organization,"
                " customer, and regulatory authorities to"
                " external provider facilities"
            ),
        ],
        "evidence_types": [
            "approved_supplier_register",
            "supplier_audit_reports",
            "supplier_performance_scorecards",
            "right_of_access_agreements",
        ],
    },
    "8.4.3": {
        "title": "Information for external providers — AS9100 additions",
        "requirements": [
            (
                "Communicate applicable requirements"
                " including key characteristics, test"
                " specifications, and supply chain"
                " requirements"
            ),
            "Flow down applicable customer and regulatory requirements to external providers",
            (
                "Require external providers to notify the"
                " organization of nonconforming product and"
                " obtain approval for disposition"
            ),
            (
                "Require external providers to flow down"
                " applicable requirements to their"
                " sub-tier providers"
            ),
        ],
        "evidence_types": [
            "purchase_order_flow_down_records",
            "sub_tier_management_records",
        ],
    },
    "8.5.1.1": {
        "title": "Control of production process changes — AS9100 additions",
        "requirements": [
            "Identify persons authorized to approve production process changes",
            (
                "Control and react to changes that affect"
                " product realization processes including"
                " supplier changes"
            ),
            (
                "Assess the effect of changes on the"
                " product including component and"
                " manufacturing changes"
            ),
            "Verify and validate changes before implementation",
            "Document evidence of change approval before implementation",
        ],
        "evidence_types": [
            "production_change_records",
            "change_impact_assessments",
            "change_approval_records",
        ],
    },
    "8.5.1.2": {
        "title": "Control of production equipment, tools, and software programs",
        "requirements": [
            "Validate production equipment, tools, and software programs used for production",
            (
                "Define requirements for maintenance and"
                " periodic re-validation of production"
                " equipment and tooling"
            ),
            "Ensure storage conditions preserve the fitness of production equipment and tooling",
            (
                "Identify production equipment and tooling"
                " status including validation or"
                " re-validation status"
            ),
        ],
        "evidence_types": [
            "tooling_validation_records",
            "tool_maintenance_records",
            "software_validation_records",
        ],
    },
    "8.5.1.3": {
        "title": "Verification of production processes (special processes)",
        "requirements": [
            (
                "Validate each special process where the"
                " result cannot be verified by subsequent"
                " monitoring or measurement"
            ),
            "Define criteria for review and approval of special processes",
            "Approve equipment and qualification of personnel for special processes",
            "Use specific methods and procedures for special processes",
            "Establish requirements for records retention of special processes",
            (
                "Re-validate special processes when there"
                " are significant changes to equipment,"
                " methods, or personnel"
            ),
        ],
        "evidence_types": [
            "special_process_validation_records",
            "process_qualification_records",
            "operator_certification_records",
        ],
    },
    "8.5.2": {
        "title": "Identification and traceability — AS9100 additions",
        "requirements": [
            "Maintain identification of products throughout the product life cycle",
            "Maintain traceability of products delivered including lot, batch, and serial numbers",
            "Accept and record customer-defined identification and traceability requirements",
        ],
        "evidence_types": [
            "traceability_records",
            "serial_number_logs",
            "lot_batch_records",
        ],
    },
    "8.5.4": {
        "title": "Preservation — AS9100 additions",
        "requirements": [
            (
                "Include provisions for handling, packaging,"
                " and preservation of limited-life and"
                " hazardous materials"
            ),
            "Control foreign object debris (FOD) prevention measures",
            "Control packaging, handling, and storage of sensitive or perishable items",
        ],
        "evidence_types": [
            "fod_prevention_records",
            "shelf_life_management_records",
            "hazardous_material_handling_records",
        ],
    },
    "8.5.5": {
        "title": "Post-delivery activities — AS9100 additions",
        "requirements": [
            (
                "Collect, analyse, and report in-service"
                " data including reliability,"
                " maintainability, and availability data"
            ),
            (
                "Cooperate with customers and relevant"
                " authorities in investigating in-service"
                " failures and events"
            ),
            "Issue and manage service bulletins and alert notifications as required",
        ],
        "evidence_types": [
            "in_service_data_reports",
            "service_bulletin_records",
            "field_failure_reports",
        ],
    },
    "8.6": {
        "title": "Release of products and services — AS9100 additions",
        "requirements": [
            (
                "Ensure all documentation required to"
                " accompany products and services is"
                " present at the time of release"
            ),
            (
                "Ensure release documentation includes"
                " records of authorization for acceptance"
                " against the acceptance criteria"
            ),
            "Ensure traceability to the person authorizing the release is maintained",
        ],
        "evidence_types": [
            "certificate_of_conformance",
            "release_notes",
            "shipping_documentation",
            "authorization_records",
        ],
    },
    "8.7": {
        "title": "Control of nonconforming outputs — AS9100 additions",
        "requirements": [
            (
                "Obtain customer and/or regulatory authority"
                " concession before use-as-is or repair"
                " disposition"
            ),
            (
                "Scrapped product shall be conspicuously"
                " and permanently marked or controlled"
                " until physically rendered unusable"
            ),
            "Prevent reintroduction of nonconforming items into the supply chain",
            "Notify customers of nonconforming product that has been delivered",
            (
                "Maintain records of all nonconforming"
                " product dispositions including"
                " concession details"
            ),
        ],
        "evidence_types": [
            "nonconformance_reports",
            "concession_records",
            "scrap_records",
            "customer_notification_records",
        ],
    },
    "9.1.1": {
        "title": "Monitoring, measurement, analysis and evaluation — AS9100 additions",
        "requirements": [
            (
                "Monitor and measure product and process"
                " characteristics as defined in the"
                " control plan"
            ),
            "Include on-time delivery performance in performance monitoring",
            (
                "Implement statistical techniques as"
                " applicable to verify acceptability of"
                " process capability"
            ),
        ],
        "evidence_types": [
            "on_time_delivery_records",
            "process_capability_studies",
            "control_plan_records",
        ],
    },
    "9.2.1": {
        "title": "Internal audit — AS9100 additions",
        "requirements": [
            (
                "Ensure audit programme covers QMS, product"
                " realization processes, and the full scope"
                " of the applicable standard"
            ),
            "Use process-based audit approach including evaluation of associated risks",
            "Report audit results to relevant management for review and corrective action",
        ],
        "evidence_types": [
            "process_audit_reports",
            "product_audit_reports",
        ],
    },
    "9.3.2": {
        "title": "Management review inputs — AS9100 additions",
        "requirements": [
            "Include review of on-time delivery performance as a management review input",
            (
                "Include review of product safety and"
                " regulatory compliance as management"
                " review inputs"
            ),
            "Include analysis of product nonconformities and field failures",
        ],
        "evidence_types": [
            "management_review_input_packages",
            "performance_trend_reports",
        ],
    },
}


def get_full_standard() -> dict[str, Any]:
    """Return a merged dictionary of ISO 9001:2015 clauses combined with AS9100 Rev D additions.

    The merge applies AS9100 additions as new subclauses under their
    respective parent clauses.  If an AS9100 addition modifies an
    existing ISO 9001 subclause (same key), the requirements and
    evidence types are extended rather than replaced.

    Returns:
        A deep-copied dictionary containing the full AS9100 Rev D
        standard structure with both ISO 9001 base and aerospace additions.
    """
    merged = copy.deepcopy(ISO9001_CLAUSES)

    for addition_key, addition_data in AS9100_ADDITIONS.items():
        parts = addition_key.split(".")
        top = parts[0]

        # Ensure top-level clause exists
        if top not in merged:
            merged[top] = {"title": f"Clause {top}", "subclauses": {}}

        subclauses = merged[top].setdefault("subclauses", {})

        if addition_key in subclauses:
            # Extend existing subclause with AS9100 additions
            existing = subclauses[addition_key]
            existing["requirements"] = (
                existing.get("requirements", []) + addition_data["requirements"]
            )
            existing["evidence_types"] = list(
                dict.fromkeys(
                    existing.get("evidence_types", []) + addition_data.get("evidence_types", [])
                )
            )
            existing["title"] = existing["title"] + " (incl. AS9100 additions)"
        else:
            # Add new subclause
            subclauses[addition_key] = copy.deepcopy(addition_data)

    return merged


def get_addition(clause_number: str) -> dict[str, Any] | None:
    """Return an AS9100-specific addition by clause number.

    Args:
        clause_number: The clause identifier (e.g. ``"8.1.1"``).

    Returns:
        The addition dictionary, or ``None`` if no AS9100-specific
        addition exists for that clause.
    """
    return AS9100_ADDITIONS.get(clause_number)


def list_additions() -> list[tuple[str, str]]:
    """Return a list of ``(clause_number, title)`` pairs for all AS9100-specific additions.

    Returns:
        A sorted list of ``(clause_number, title)`` tuples.
    """
    additions = [(key, data["title"]) for key, data in AS9100_ADDITIONS.items()]
    additions.sort(key=lambda item: list(map(int, item[0].split("."))))
    return additions
