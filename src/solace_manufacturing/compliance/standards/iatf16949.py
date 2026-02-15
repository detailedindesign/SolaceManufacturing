"""IATF 16949:2016 automotive-specific additions to ISO 9001:2015.

IATF 16949:2016 incorporates all of ISO 9001:2015 and adds
automotive industry-specific requirements.  This module defines
only the *additional* clauses that extend or augment the base
ISO 9001:2015 standard, including references to the five core tools
(APQP, PPAP, FMEA, MSA, SPC).
"""

from __future__ import annotations

import copy
from typing import Any

from solace_manufacturing.compliance.standards.iso9001 import (
    ISO9001_CLAUSES,
)

IATF16949_ADDITIONS: dict[str, Any] = {
    "4.3.1": {
        "title": ("Determining the scope of the QMS \u2014 supplemental"),
        "requirements": [
            ("Include support functions whether on-site or remote in the QMS scope"),
            (
                "Only permitted exclusion is ISO 9001"
                " clause 8.3 (Design and development)"
                " with documented justification"
            ),
        ],
        "evidence_types": [
            "scope_statement",
            "exclusion_justification",
        ],
    },
    "4.3.2": {
        "title": "Customer-specific requirements",
        "requirements": [
            ("Identify and integrate customer-specific requirements into the QMS"),
            ("Evaluate customer-specific requirements and include them in QMS scope"),
        ],
        "evidence_types": [
            "customer_specific_requirements_register",
            "csr_compliance_matrix",
        ],
    },
    "4.4.1.1": {
        "title": "Conformance of products and processes",
        "requirements": [
            (
                "Ensure conformance of all products"
                " and processes including service"
                " parts and outsourced items"
            ),
            ("Apply risk-based thinking to all processes affecting product quality"),
        ],
        "evidence_types": [
            "process_conformance_records",
            "risk_assessment_records",
        ],
    },
    "4.4.1.2": {
        "title": "Product safety",
        "requirements": [
            (
                "Implement documented processes for"
                " management of product-safety related"
                " products and manufacturing processes"
            ),
            ("Include identification of statutory and regulatory product-safety requirements"),
            ("Customer notification upon identification of potential product-safety issues"),
            (
                "Design FMEA and Process FMEA"
                " including special characteristics"
                " identified for safety"
            ),
            ("Identification and control of safety-related characteristics at manufacture"),
            ("Approval of control plans and Process FMEAs for safety-related items"),
            ("Reaction plans for safety-related items (ref. IATF annex)"),
            ("Define escalation process and information flow including top management"),
            (
                "Training requirements for personnel"
                " involved in product-safety related"
                " products and processes"
            ),
            (
                "Traceability requirements for"
                " product-safety related items to"
                " lot or serial number level"
            ),
            ("Lessons-learned and actions taken for new product introductions"),
        ],
        "evidence_types": [
            "product_safety_plan",
            "safety_fmea",
            "safety_characteristics_list",
            "safety_training_records",
        ],
    },
    "5.1.1.1": {
        "title": "Corporate responsibility",
        "requirements": [
            (
                "Define and implement corporate"
                " responsibility policies including"
                " anti-bribery, employee code of"
                " conduct, and ethics escalation"
                " policy (whistle-blower policy)"
            ),
        ],
        "evidence_types": [
            "corporate_responsibility_policy",
            "code_of_conduct",
            "ethics_hotline_records",
        ],
    },
    "5.1.1.2": {
        "title": "Process effectiveness and efficiency",
        "requirements": [
            (
                "Top management shall review product"
                " realization processes and support"
                " processes to evaluate and improve"
                " their effectiveness and efficiency"
            ),
            ("Include results of process review activities in management review input"),
        ],
        "evidence_types": [
            "process_review_reports",
            "efficiency_improvement_records",
        ],
    },
    "5.1.1.3": {
        "title": "Process owners",
        "requirements": [
            (
                "Top management shall identify"
                " process owners who are responsible"
                " for managing the organization's"
                " processes and related outputs"
            ),
            ("Process owners shall understand their roles and be competent to perform those roles"),
        ],
        "evidence_types": [
            "process_owner_assignments",
            "process_owner_competence_records",
        ],
    },
    "5.3.1": {
        "title": ("Organizational roles, responsibilities and authorities \u2014 supplemental"),
        "requirements": [
            (
                "Assign personnel with responsibility"
                " and authority to ensure customer"
                " requirements are met"
            ),
            (
                "Include selection of special"
                " characteristics, setting quality"
                " objectives, and training"
            ),
            (
                "Include corrective and preventive"
                " actions, product design and"
                " development, capacity analysis"
            ),
            ("Include logistics information, customer scorecards, and customer portal reviews"),
        ],
        "evidence_types": [
            "responsibility_matrix",
            "customer_representative_assignments",
        ],
    },
    "5.3.2": {
        "title": ("Responsibility and authority for product requirements and corrective actions"),
        "requirements": [
            (
                "Ensure personnel responsible for"
                " conformity have authority to stop"
                " shipment and stop production to"
                " correct quality problems"
            ),
            (
                "Ensure adequate staffing of personnel"
                " with product-quality responsibilities"
                " on all production shifts"
            ),
        ],
        "evidence_types": [
            "stop_ship_authority_records",
            "shift_staffing_plans",
        ],
    },
    "6.1.2.1": {
        "title": "Risk analysis",
        "requirements": [
            (
                "Include in risk analysis at a minimum"
                " lessons learned from product recalls,"
                " product audits, field returns and"
                " repairs, complaints, scrap, and"
                " rework"
            ),
            ("Retain documented information as evidence of results of risk analysis"),
        ],
        "evidence_types": [
            "risk_analysis_records",
            "lessons_learned_database",
            "warranty_analysis_reports",
        ],
    },
    "6.1.2.2": {
        "title": "Preventive action",
        "requirements": [
            (
                "Determine and implement preventive"
                " actions to eliminate causes of"
                " potential nonconformities in order"
                " to prevent their occurrence"
            ),
            (
                "Follow a defined process including"
                " determining potential"
                " nonconformities and their causes"
            ),
            ("Evaluate the need for action to prevent occurrence of nonconformities"),
            "Determine and implement action needed",
            ("Retain documented information of actions taken"),
            (
                "Use preventive actions to prevent"
                " occurrence of nonconformities in"
                " similar processes"
            ),
        ],
        "evidence_types": [
            "preventive_action_records",
            "error_proofing_records",
        ],
    },
    "6.1.2.3": {
        "title": "Contingency plans",
        "requirements": [
            (
                "Identify and evaluate internal and"
                " external risks to all manufacturing"
                " processes and infrastructure"
                " equipment essential to maintain"
                " production output"
            ),
            (
                "Define contingency plans to ensure"
                " continuity of supply in the event"
                " of key equipment failures,"
                " interruption from externally"
                " provided products, processes, and"
                " services, recurring natural"
                " disasters, fire, utility"
                " interruptions, cyber-attacks,"
                " labour shortages, or infrastructure"
                " disruptions"
            ),
            (
                "Include a notification process to"
                " inform interested parties of the"
                " extent and duration of any situation"
                " impacting customer operations"
            ),
            ("Periodically test contingency plans for effectiveness (e.g. simulations)"),
            (
                "Conduct contingency plan reviews"
                " (at minimum annually) using a"
                " multidisciplinary team including"
                " top management"
            ),
            ("Retain documented information of revisions and authorized persons approving changes"),
        ],
        "evidence_types": [
            "contingency_plans",
            "business_continuity_plan",
            "contingency_test_records",
        ],
    },
    "7.1.3.1": {
        "title": ("Plant, facility, and equipment planning"),
        "requirements": [
            (
                "Use a multidisciplinary approach for"
                " developing and improving plant,"
                " facility, and equipment plans"
            ),
            ("Optimize material flow, material handling, and value-added use of floor space"),
            (
                "Develop methods to evaluate"
                " manufacturing feasibility for new"
                " operations or product launch"
            ),
            ("Implement manufacturing feasibility assessments including capacity planning"),
        ],
        "evidence_types": [
            "plant_layout_plans",
            "manufacturing_feasibility_assessments",
            "capacity_plans",
        ],
    },
    "7.1.5.1.1": {
        "title": "Measurement system analysis (MSA)",
        "requirements": [
            (
                "Conduct statistical studies to"
                " analyse the variation present in"
                " the results of each type of"
                " inspection, measurement, and test"
                " equipment system identified in the"
                " control plan"
            ),
            (
                "Apply analytical methods and"
                " acceptance criteria that conform"
                " to those in reference manuals on"
                " measurement systems analysis"
                " (e.g. MSA reference manual)"
            ),
            (
                "Other analytical methods and"
                " acceptance criteria may be used if"
                " approved by the customer"
            ),
            (
                "Retain records of customer acceptance"
                " of alternative methods along with"
                " results from alternative MSA"
            ),
            (
                "Priority for MSA studies shall be"
                " given to critical or special product"
                " and process characteristics"
            ),
        ],
        "evidence_types": [
            "msa_study_reports",
            "gage_r_and_r_studies",
            "measurement_system_records",
        ],
    },
    "7.1.5.2.1": {
        "title": "Calibration/verification records",
        "requirements": [
            ("Establish a documented process for managing calibration and verification records"),
            (
                "Retain records of"
                " calibration/verification activity"
                " for all gauges, measurement, and"
                " test equipment needed to provide"
                " evidence of conformity to internal,"
                " customer, and regulatory"
                " requirements"
            ),
            (
                "Ensure equipment identification"
                " including equipment standard"
                " against which it is calibrated,"
                " revision status following"
                " engineering changes,"
                " out-of-specification readings as"
                " received for"
                " calibration/verification,"
                " notification to customer if suspect"
                " product or material has been"
                " shipped"
            ),
        ],
        "evidence_types": [
            "calibration_records",
            "calibration_certificates",
            "out_of_spec_notification_records",
        ],
    },
    "7.1.5.3.1": {
        "title": "Internal laboratory",
        "requirements": [
            (
                "Internal laboratory facilities shall"
                " include a defined scope including"
                " capability to perform required"
                " inspection, test, or calibration"
                " services"
            ),
            (
                "Include technical requirements"
                " including adequacy of laboratory"
                " procedures, competency of"
                " personnel, testing of product,"
                " capability to perform services"
                " correctly traceable to the relevant"
                " process standard, and review of"
                " related records"
            ),
        ],
        "evidence_types": [
            "laboratory_scope_document",
            "laboratory_procedure_documents",
            "laboratory_competence_records",
        ],
    },
    "7.1.5.3.2": {
        "title": "External laboratory",
        "requirements": [
            (
                "External laboratory facilities used"
                " for inspection, test, or calibration"
                " services shall have a defined scope"
                " that includes the capability to"
                " perform required activities"
            ),
            ("Evidence of accreditation to ISO/IEC 17025 or national equivalent shall be retained"),
            ("Where an accredited laboratory is not available, use customer-approved facilities"),
        ],
        "evidence_types": [
            "external_lab_accreditation_certificates",
            "customer_approved_lab_list",
        ],
    },
    "7.2.1": {
        "title": "Competence \u2014 supplemental",
        "requirements": [
            (
                "Establish and maintain documented"
                " processes for identifying training"
                " needs including awareness"
            ),
            (
                "Ensure personnel performing specified"
                " tasks are qualified, with particular"
                " attention to customer requirements"
            ),
        ],
        "evidence_types": [
            "training_needs_analysis",
            "qualification_records",
        ],
    },
    "7.2.3": {
        "title": "Internal auditor competency",
        "requirements": [
            (
                "Implement a documented process to"
                " verify that internal auditors are"
                " competent taking into account"
                " customer-specific requirements"
            ),
            ("Maintain a list of qualified internal auditors"),
            (
                "Internal quality management system"
                " auditors, manufacturing process"
                " auditors, and product auditors"
                " shall demonstrate minimum"
                " competencies including understanding"
                " of the automotive process approach"
                " for auditing, understanding of"
                " applicable customer-specific"
                " requirements, understanding of"
                " ISO 9001 and IATF 16949"
                " requirements, understanding of"
                " applicable core tools, and"
                " understanding of how to plan,"
                " conduct, report, and close out"
                " audit findings"
            ),
        ],
        "evidence_types": [
            "internal_auditor_qualification_records",
            "auditor_competence_matrix",
            "auditor_training_records",
        ],
    },
    "7.2.4": {
        "title": "Second-party auditor competency",
        "requirements": [
            (
                "Demonstrate competency of"
                " second-party auditors per customer"
                " and regulatory requirements"
            ),
            (
                "Second-party auditors shall meet"
                " customer-specific requirements for"
                " auditor qualification"
            ),
        ],
        "evidence_types": [
            "second_party_auditor_qualifications",
        ],
    },
    "8.3.2.1": {
        "title": ("Design and development planning \u2014 supplemental"),
        "requirements": [
            (
                "Ensure design and development"
                " planning includes all affected"
                " stakeholders within the organization"
                " and its supply chain"
                " (multidisciplinary approach)"
            ),
            (
                "Use product design and development"
                " activities in a manner that"
                " emphasizes error prevention over"
                " error detection"
            ),
            ("Document the design and development process"),
        ],
        "evidence_types": [
            "apqp_plans",
            "design_planning_documents",
            "multidisciplinary_team_records",
        ],
    },
    "8.3.3.1": {
        "title": "Product design input",
        "requirements": [
            (
                "Identify, document, and review"
                " product design input requirements"
                " as a result of contract review"
            ),
            (
                "Include product specifications,"
                " boundary and interface requirements,"
                " identification, traceability, and"
                " packaging"
            ),
            ("Include consideration of design alternatives"),
            ("Include assessment of risks with input requirements including feasibility analysis"),
            (
                "Include targets for product quality,"
                " life, reliability, durability,"
                " maintainability, timing, and cost"
            ),
            (
                "Include applicable statutory and"
                " regulatory requirements of"
                " customer-identified country of"
                " destination (if provided)"
            ),
            "Include embedded software requirements",
        ],
        "evidence_types": [
            "design_input_requirements",
            "feasibility_review_records",
            "software_requirements_specifications",
        ],
    },
    "8.3.3.2": {
        "title": "Manufacturing process design input",
        "requirements": [
            ("Identify, document, and review manufacturing process design input requirements"),
            (
                "Include product design output data,"
                " targets for productivity, process"
                " capability, timing, and cost"
            ),
            ("Include customer requirements (if any) and experience from previous developments"),
            (
                "Include use of error-proofing"
                " appropriate to the degree of risk"
                " in the design FMEA and process FMEA"
            ),
        ],
        "evidence_types": [
            "process_design_inputs",
            "process_fmea",
            "error_proofing_requirements",
        ],
    },
    "8.3.3.3": {
        "title": "Special characteristics",
        "requirements": [
            (
                "Use a multidisciplinary approach to"
                " establish, document, and implement"
                " processes to identify special"
                " characteristics including those"
                " determined by risk analysis"
            ),
            ("Include all special characteristics in the control plan"),
            ("Comply with customer-specified definitions and symbols"),
            (
                "Identify process control documents"
                " including drawings, FMEAs, control"
                " plans, and work instructions with"
                " the customer's special"
                " characteristic symbol or the"
                " organization's equivalent to"
                " include those process steps that"
                " affect special characteristics"
            ),
        ],
        "evidence_types": [
            "special_characteristics_list",
            "control_plans",
            "marked_drawings",
        ],
    },
    "8.3.4.4": {
        "title": "Product approval process (PPAP)",
        "requirements": [
            (
                "Establish a product and manufacturing"
                " process approval procedure"
                " conforming to requirements defined"
                " by the customer"
            ),
            (
                "Approve externally provided products"
                " and services per customer"
                " requirements before submission to"
                " the customer"
            ),
            ("Obtain documented product approval prior to shipment if required by the customer"),
            ("Retain records of approval as documented information"),
        ],
        "evidence_types": [
            "ppap_submission_packages",
            "customer_approval_records",
            "supplier_ppap_records",
        ],
    },
    "8.5.1.1": {
        "title": "Control plan",
        "requirements": [
            (
                "Develop control plans at the system,"
                " subsystem, component, and/or"
                " material level for the relevant"
                " manufacturing site and all supplied"
                " product including processes for"
                " bulk materials and parts"
            ),
            (
                "Include pre-launch and production"
                " control plans and link them to"
                " design FMEA and process FMEA"
                " outputs"
            ),
            (
                "Control plans shall include controls"
                " used for manufacturing process"
                " control including verification of"
                " job setups, first-off/last-off part"
                " validation, methods for monitoring"
                " of control exercised over special"
                " characteristics, required inspection"
                " and test methods"
            ),
            (
                "Include reaction plan and escalation"
                " process for the event of"
                " nonconforming product detection"
            ),
            (
                "Review and update control plans when"
                " any relevant change occurs including"
                " product change, manufacturing"
                " process change, measurement or"
                " control method change, logistics"
                " change, or when customer complaints"
                " or recalls occur"
            ),
            ("Customer approval may be required after review or update of the control plan"),
        ],
        "evidence_types": [
            "control_plans",
            "pre_launch_control_plans",
            "production_control_plans",
        ],
    },
    "8.5.1.2": {
        "title": ("Standardized work \u2014 operator instructions and visual standards"),
        "requirements": [
            (
                "Ensure standardized work documents"
                " are communicated to and understood"
                " by the employees who are responsible"
                " for performing the work"
            ),
            (
                "Standardized work documents shall be"
                " legible and presented in a language"
                " understood by the personnel"
            ),
            ("Include standardized work documents that are accessible at the point of use"),
        ],
        "evidence_types": [
            "standardized_work_instructions",
            "visual_standard_documents",
            "operator_instruction_sheets",
        ],
    },
    "8.5.1.5": {
        "title": "Total productive maintenance",
        "requirements": [
            ("Develop, implement, and maintain a documented total productive maintenance system"),
            (
                "Include identification of process"
                " equipment necessary to produce"
                " conforming product at the required"
                " volume"
            ),
            ("Include availability of replacement parts for equipment in the TPM system"),
            ("Include provision of resources for machine, equipment, and facility maintenance"),
            ("Packaging and preservation of equipment, tooling, and gauging"),
            ("Include applicable customer-specific requirements"),
            (
                "Include documented maintenance"
                " objectives such as OEE, MTBF, and"
                " MTTR, and preventive maintenance"
                " compliance metrics"
            ),
            (
                "Regular review of the maintenance"
                " plan and objectives and a documented"
                " action plan to address corrective"
                " actions where objectives are not"
                " achieved"
            ),
            ("Use of predictive maintenance methods as applicable"),
            "Periodic overhaul of equipment",
        ],
        "evidence_types": [
            "tpm_program_documents",
            "maintenance_objective_records",
            "oee_reports",
            "predictive_maintenance_records",
        ],
    },
    "8.5.6.1": {
        "title": ("Change management \u2014 supplemental"),
        "requirements": [
            (
                "Establish a documented process to"
                " control and react to changes that"
                " impact product realization"
            ),
            (
                "Evaluate the effects of all changes"
                " including those made by the"
                " organization, the customer, or any"
                " supplier"
            ),
            (
                "Validate changes before"
                " implementation to confirm that they"
                " meet customer and regulatory"
                " requirements"
            ),
            (
                "Where required by the customer,"
                " provide written notification of"
                " product/process change and obtain"
                " customer approval before"
                " implementation"
            ),
            ("For automotive products, retain a record of the production validation run-off date"),
        ],
        "evidence_types": [
            "change_management_records",
            "customer_change_notifications",
            "production_trial_run_records",
        ],
    },
    "8.7.1.1": {
        "title": ("Customer authorization for concession"),
        "requirements": [
            (
                "Obtain a customer concession or"
                " deviation permit prior to further"
                " processing whenever the product or"
                " manufacturing process is different"
                " from that which is currently"
                " approved"
            ),
            (
                "Obtain customer authorization before"
                " further processing for use-as-is"
                " and rework dispositions"
            ),
            (
                "Maintain a record of the expiration"
                " date or quantity authorized under"
                " the concession"
            ),
            (
                "Ensure material shipped under"
                " concession or deviation permit is"
                " properly identified on each"
                " shipping container"
            ),
            ("This applies equally to purchased product and the organization's own processes"),
        ],
        "evidence_types": [
            "concession_records",
            "deviation_permits",
            "customer_authorization_records",
        ],
    },
    "8.7.1.2": {
        "title": "Control of reworked product",
        "requirements": [
            (
                "Use risk analysis methodology (such"
                " as FMEA) to assess risks in the"
                " rework process before a decision to"
                " rework the product"
            ),
            (
                "Retain documented information on the"
                " disposition of reworked product"
                " including quantity, disposition,"
                " disposition date, and applicable"
                " traceability information"
            ),
        ],
        "evidence_types": [
            "rework_instructions",
            "rework_risk_analysis",
            "rework_disposition_records",
        ],
    },
    "8.7.1.3": {
        "title": "Control of repaired product",
        "requirements": [
            (
                "Obtain customer authorization"
                " (concession) for repair of product"
                " before implementing the repair"
                " process"
            ),
            ("Use risk analysis methodology (such as FMEA) to assess risks in the repair process"),
            (
                "Verify repaired product to the"
                " control plan and documented"
                " procedures to confirm conformance"
                " to specifications"
            ),
            (
                "Retain documented information on the"
                " disposition of repaired product"
                " including quantity, disposition,"
                " disposition date, and applicable"
                " traceability information"
            ),
        ],
        "evidence_types": [
            "repair_instructions",
            "repair_risk_analysis",
            "repair_concession_records",
        ],
    },
    "9.1.1.1": {
        "title": ("Monitoring and measurement of manufacturing processes"),
        "requirements": [
            (
                "Perform process studies on all new"
                " manufacturing or assembly processes"
                " to verify process capability and"
                " provide additional input for process"
                " control including special"
                " characteristics"
            ),
            (
                "Maintain manufacturing process"
                " capability or performance as"
                " specified by the customer part"
                " approval process requirements"
            ),
            (
                "Ensure implementation of control"
                " plans and process flow diagrams"
                " including adherence to specified"
                " measurement techniques, sampling"
                " plans, acceptance criteria, and"
                " reaction plans for out-of-control"
                " events"
            ),
            ("Record significant process events such as tool changes and machine repairs"),
            (
                "Initiate a reaction plan from the"
                " control plan and evaluate for"
                " nonconforming product when process"
                " capability indices (Cpk, Ppk) are"
                " unstable or statistically"
                " non-capable"
            ),
            (
                "Include corrective action plans"
                " indicating specific timing and"
                " assigned responsibilities to ensure"
                " the process becomes stable and"
                " statistically capable"
            ),
        ],
        "evidence_types": [
            "spc_charts",
            "process_capability_studies",
            "cpk_ppk_reports",
            "reaction_plan_records",
        ],
    },
    "9.1.1.2": {
        "title": "Identification of statistical tools",
        "requirements": [
            (
                "Determine appropriate use of"
                " statistical tools during APQP or"
                " equivalent activity and include in"
                " the design FMEA or process FMEA"
                " and the control plan"
            ),
            (
                "Ensure statistical concepts such as"
                " variation, stability, process"
                " capability, and the consequences of"
                " over-adjustment are understood and"
                " utilized throughout the"
                " organization"
            ),
        ],
        "evidence_types": [
            "statistical_tools_selection_records",
            "apqp_statistical_plans",
        ],
    },
    "9.1.2.1": {
        "title": ("Customer satisfaction \u2014 supplemental"),
        "requirements": [
            (
                "Monitor customer satisfaction through"
                " continual evaluation of internal and"
                " external performance indicators"
            ),
            (
                "Performance indicators shall be"
                " based on objective evidence and"
                " include but not be limited to"
                " delivered part quality performance,"
                " customer disruptions including field"
                " returns and recalls and warranty"
                " claims, delivery schedule"
                " performance, customer notifications"
                " related to quality or delivery"
                " issues, and customer-specific portal"
                " performance if applicable"
            ),
            (
                "Monitor performance of manufacturing"
                " processes to demonstrate compliance"
                " with customer requirements for"
                " product quality and process"
                " efficiency"
            ),
        ],
        "evidence_types": [
            "customer_scorecard_records",
            "warranty_analysis_reports",
            "customer_portal_data",
        ],
    },
    "9.2.2.1": {
        "title": "Internal audit programme",
        "requirements": [
            ("Shall include a QMS audit, manufacturing process audit, and product audit programme"),
            (
                "Audit the entire QMS over each"
                " three-year calendar period as per"
                " annually-scheduled plan"
            ),
            (
                "Manufacturing process audits shall"
                " cover all applicable manufacturing"
                " processes over each three-year"
                " calendar period to determine their"
                " effectiveness"
            ),
            (
                "Product audits shall cover"
                " customer-specified requirements at"
                " appropriate stages of production"
                " and delivery, at a defined frequency"
            ),
            (
                "Increase frequency of auditing when"
                " internal or external nonconformities"
                " or customer complaints occur"
            ),
        ],
        "evidence_types": [
            "three_year_audit_plan",
            "process_audit_schedule",
            "product_audit_schedule",
            "audit_frequency_justification",
        ],
    },
    "9.3.2.1": {
        "title": ("Management review inputs \u2014 supplemental"),
        "requirements": [
            (
                "Input to management review shall"
                " include cost of poor quality"
                " (internal and external failure"
                " costs)"
            ),
            ("Include measures of process effectiveness and efficiency"),
            ("Include measures of product conformance"),
            (
                "Include assessments of manufacturing"
                " feasibility for changes to existing"
                " operations and for new facilities"
                " or new product (as applicable)"
            ),
            (
                "Include review of customer"
                " satisfaction results and comparison"
                " against defined performance"
                " indicators"
            ),
            (
                "Include review of warranty"
                " performance (where applicable) and"
                " review of customer scorecards"
                " (where applicable)"
            ),
            (
                "Include identification of potential"
                " field failures identified through"
                " risk analysis (such as FMEA)"
            ),
            (
                "Include review of actual field"
                " failures and their impact on safety"
                " or the environment"
            ),
        ],
        "evidence_types": [
            "cost_of_quality_reports",
            "manufacturing_feasibility_reports",
            "warranty_performance_reports",
            "field_failure_analysis_reports",
        ],
    },
    "10.2.3": {
        "title": "Problem solving",
        "requirements": [
            (
                "Implement documented problem-solving"
                " processes including root cause"
                " analysis, implementation of"
                " corrective and containment actions,"
                " and verification of effectiveness"
            ),
            (
                "Where a customer-prescribed"
                " problem-solving process exists"
                " (e.g., 8D, 5-Why, A3), use that"
                " process unless otherwise authorized"
                " by the customer"
            ),
        ],
        "evidence_types": [
            "8d_reports",
            "root_cause_analysis_records",
            "containment_action_records",
        ],
    },
    "10.2.4": {
        "title": "Error-proofing",
        "requirements": [
            (
                "Implement a documented process for"
                " determining the use of appropriate"
                " error-proofing methodologies"
            ),
            ("Detail the error-proofing method used in the process FMEA and the control plan"),
            (
                "Verify error-proofing devices at"
                " defined frequencies (documented in"
                " the control plan)"
            ),
            ("Include challenge parts where applicable and retain records"),
        ],
        "evidence_types": [
            "error_proofing_verification_records",
            "poka_yoke_device_list",
            "challenge_part_records",
        ],
    },
    "10.2.5": {
        "title": "Warranty management systems",
        "requirements": [
            (
                "When required to participate in a"
                " customer warranty management"
                " system, implement a warranty"
                " management process"
            ),
            ("Include a process for warranty part analysis, including NTF (no trouble found)"),
        ],
        "evidence_types": [
            "warranty_management_procedure",
            "ntf_analysis_records",
            "warranty_claim_records",
        ],
    },
    "10.3.1": {
        "title": ("Continual improvement \u2014 supplemental"),
        "requirements": [
            ("Implement a continual improvement process for all processes in the QMS"),
            (
                "Identify manufacturing processes and"
                " controls that need improvement"
                " using statistical process data"
            ),
            ("Prioritize improvement projects based on risk analysis and cost of poor quality"),
        ],
        "evidence_types": [
            "continual_improvement_project_records",
            "cost_of_poor_quality_analysis",
            "improvement_prioritization_records",
        ],
    },
}


def get_full_standard() -> dict[str, Any]:
    """Return a merged dictionary of ISO 9001:2015 clauses.

    Combines ISO 9001:2015 clauses with IATF 16949:2016
    additions.

    The merge applies IATF additions as new subclauses under their
    respective parent clauses.  If an IATF addition modifies an
    existing ISO 9001 subclause (same key), the requirements and
    evidence types are extended rather than replaced.

    Returns:
        A deep-copied dictionary containing the full
        IATF 16949:2016 standard structure with both ISO 9001
        base and automotive additions.
    """
    merged = copy.deepcopy(ISO9001_CLAUSES)

    for clause_key, addition in IATF16949_ADDITIONS.items():
        parts = clause_key.split(".")
        top = parts[0]

        if top not in merged:
            merged[top] = {
                "title": f"Clause {top}",
                "subclauses": {},
            }

        subclauses = merged[top].setdefault("subclauses", {})

        if clause_key in subclauses:
            existing = subclauses[clause_key]
            existing["requirements"] = existing.get("requirements", []) + addition["requirements"]
            existing["evidence_types"] = list(
                dict.fromkeys(
                    existing.get("evidence_types", []) + addition.get("evidence_types", [])
                )
            )
            existing["title"] = existing["title"] + " (incl. IATF 16949 additions)"
        else:
            subclauses[clause_key] = copy.deepcopy(addition)

    return merged


def get_addition(
    clause_number: str,
) -> dict[str, Any] | None:
    """Return an IATF 16949-specific addition.

    Args:
        clause_number: The clause identifier
            (e.g. ``"8.5.1.1"``).

    Returns:
        The addition dictionary, or ``None`` if no
        IATF-specific addition exists for that clause.
    """
    return IATF16949_ADDITIONS.get(clause_number)


def list_additions() -> list[tuple[str, str]]:
    """Return ``(clause_number, title)`` pairs.

    Lists all IATF-specific additions.

    Returns:
        A sorted list of ``(clause_number, title)``
        tuples.
    """
    additions = [(key, data["title"]) for key, data in IATF16949_ADDITIONS.items()]
    additions.sort(key=lambda item: list(map(int, item[0].split("."))))
    return additions
