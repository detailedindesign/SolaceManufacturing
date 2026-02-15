"""ISO 9001:2015 Quality Management System clause mapping.

Provides a complete data structure covering clauses 4-10 of
ISO 9001:2015 with their actual titles, key requirements, and
expected evidence types.
"""

from __future__ import annotations

from typing import Any, cast

ISO9001_CLAUSES: dict[str, Any] = {
    "4": {
        "title": "Context of the Organization",
        "subclauses": {
            "4.1": {
                "title": "Understanding the organization and its context",
                "requirements": [
                    (
                        "Determine external and internal issues"
                        " relevant to purpose and strategic"
                        " direction"
                    ),
                    "Monitor and review information about these issues",
                ],
                "evidence_types": [
                    "documented_information",
                    "management_review_minutes",
                ],
            },
            "4.2": {
                "title": ("Understanding the needs and expectations of interested parties"),
                "requirements": [
                    "Determine interested parties relevant to the QMS",
                    ("Determine the relevant requirements of these interested parties"),
                    (
                        "Monitor and review information about"
                        " interested parties and their"
                        " requirements"
                    ),
                ],
                "evidence_types": [
                    "stakeholder_register",
                    "documented_information",
                    "management_review_minutes",
                ],
            },
            "4.3": {
                "title": ("Determining the scope of the quality management system"),
                "requirements": [
                    ("Determine boundaries and applicability of the QMS to establish its scope"),
                    (
                        "Consider external and internal issues"
                        " (4.1) and requirements of interested"
                        " parties (4.2)"
                    ),
                    ("Determine types of products and services covered"),
                    ("Justify any requirement that cannot be applied"),
                    ("QMS scope shall be available and maintained as documented information"),
                ],
                "evidence_types": [
                    "quality_manual",
                    "scope_statement",
                    "documented_information",
                ],
            },
            "4.4": {
                "title": ("Quality management system and its processes"),
                "requirements": [
                    (
                        "Establish, implement, maintain, and"
                        " continually improve the QMS including"
                        " needed processes"
                    ),
                    ("Determine inputs required and outputs expected from processes"),
                    ("Determine sequence and interaction of processes"),
                    (
                        "Determine criteria, methods,"
                        " measurements, and performance"
                        " indicators for process control"
                    ),
                    ("Determine resources needed and ensure availability"),
                    ("Assign responsibilities and authorities for processes"),
                    ("Address risks and opportunities as determined per 6.1"),
                    ("Evaluate processes and implement changes needed to ensure intended results"),
                    "Improve processes and the QMS",
                    ("Maintain documented information to support process operation"),
                    (
                        "Retain documented information to have"
                        " confidence processes are carried out"
                        " as planned"
                    ),
                ],
                "evidence_types": [
                    "process_map",
                    "turtle_diagrams",
                    "procedure_documents",
                    "process_performance_records",
                ],
            },
        },
    },
    "5": {
        "title": "Leadership",
        "subclauses": {
            "5.1": {
                "title": "Leadership and commitment",
                "requirements": [
                    (
                        "Top management shall demonstrate"
                        " leadership and commitment with"
                        " respect to the QMS"
                    ),
                    ("Take accountability for the effectiveness of the QMS"),
                    (
                        "Ensure quality policy and quality"
                        " objectives are established and"
                        " compatible with strategic direction"
                    ),
                    (
                        "Ensure integration of QMS requirements"
                        " into the organization's business"
                        " processes"
                    ),
                    ("Promote the use of the process approach and risk-based thinking"),
                    ("Ensure resources needed for the QMS are available"),
                    ("Communicate the importance of effective quality management"),
                    ("Ensure the QMS achieves its intended results"),
                    ("Engage, direct, and support persons to contribute to QMS effectiveness"),
                    "Promote improvement",
                    ("Support other relevant management roles to demonstrate leadership"),
                    (
                        "Ensure customer focus by determining"
                        " and meeting customer and regulatory"
                        " requirements"
                    ),
                    (
                        "Address risks and opportunities that"
                        " can affect conformity of products"
                        " and services"
                    ),
                    ("Maintain focus on enhancing customer satisfaction"),
                ],
                "evidence_types": [
                    "management_review_minutes",
                    "leadership_commitment_records",
                    "resource_allocation_records",
                    "customer_satisfaction_data",
                ],
            },
            "5.2": {
                "title": "Policy",
                "requirements": [
                    (
                        "Establish, implement, and maintain a"
                        " quality policy appropriate to the"
                        " purpose and context"
                    ),
                    ("Quality policy provides a framework for setting quality objectives"),
                    ("Quality policy includes a commitment to satisfy applicable requirements"),
                    ("Quality policy includes a commitment to continual improvement of the QMS"),
                    ("Quality policy shall be available as documented information"),
                    (
                        "Quality policy shall be communicated,"
                        " understood, and applied within the"
                        " organization"
                    ),
                    (
                        "Quality policy shall be available to"
                        " relevant interested parties as"
                        " appropriate"
                    ),
                ],
                "evidence_types": [
                    "quality_policy_document",
                    "communication_records",
                    "training_records",
                ],
            },
            "5.3": {
                "title": ("Organizational roles, responsibilities and authorities"),
                "requirements": [
                    (
                        "Top management shall ensure"
                        " responsibilities and authorities are"
                        " assigned, communicated, and understood"
                    ),
                    (
                        "Assign responsibility and authority for"
                        " ensuring the QMS conforms to ISO 9001"
                        " requirements"
                    ),
                    (
                        "Assign responsibility and authority for"
                        " ensuring processes deliver intended"
                        " outputs"
                    ),
                    (
                        "Assign responsibility and authority for"
                        " reporting on QMS performance and"
                        " improvement opportunities"
                    ),
                    (
                        "Assign responsibility and authority for"
                        " ensuring promotion of customer focus"
                    ),
                    (
                        "Assign responsibility and authority for"
                        " ensuring QMS integrity during changes"
                    ),
                ],
                "evidence_types": [
                    "organization_chart",
                    "job_descriptions",
                    "responsibility_matrix",
                    "appointment_letters",
                ],
            },
        },
    },
    "6": {
        "title": "Planning",
        "subclauses": {
            "6.1": {
                "title": ("Actions to address risks and opportunities"),
                "requirements": [
                    (
                        "Consider issues from 4.1 and"
                        " requirements from 4.2 and determine"
                        " risks and opportunities"
                    ),
                    ("Plan actions to address risks and opportunities"),
                    ("Give assurance the QMS can achieve its intended results"),
                    "Enhance desirable effects",
                    "Prevent or reduce undesired effects",
                    "Achieve improvement",
                    ("Plan how to integrate and implement actions into QMS processes"),
                    ("Plan how to evaluate effectiveness of these actions"),
                    ("Actions shall be proportionate to the potential impact on conformity"),
                ],
                "evidence_types": [
                    "risk_register",
                    "risk_assessment_records",
                    "opportunity_analysis",
                    "action_plans",
                ],
            },
            "6.2": {
                "title": ("Quality objectives and planning to achieve them"),
                "requirements": [
                    ("Establish quality objectives at relevant functions, levels, and processes"),
                    ("Quality objectives shall be consistent with the quality policy"),
                    "Quality objectives shall be measurable",
                    ("Quality objectives shall take into account applicable requirements"),
                    ("Quality objectives shall be relevant to conformity of products and services"),
                    (
                        "Quality objectives shall be relevant"
                        " to enhancement of customer"
                        " satisfaction"
                    ),
                    "Quality objectives shall be monitored",
                    "Quality objectives shall be communicated",
                    ("Quality objectives shall be updated as appropriate"),
                    ("Maintain documented information on quality objectives"),
                    (
                        "Determine what will be done, what"
                        " resources are needed, who will be"
                        " responsible"
                    ),
                    (
                        "Determine when objectives will be"
                        " completed and how results will be"
                        " evaluated"
                    ),
                ],
                "evidence_types": [
                    "quality_objectives_document",
                    "kpi_dashboards",
                    "management_review_minutes",
                    "action_plans",
                ],
            },
            "6.3": {
                "title": "Planning of changes",
                "requirements": [
                    ("Changes to the QMS shall be carried out in a planned manner"),
                    ("Consider the purpose of the changes and their potential consequences"),
                    "Consider the integrity of the QMS",
                    "Consider the availability of resources",
                    ("Consider the allocation or reallocation of responsibilities and authorities"),
                ],
                "evidence_types": [
                    "change_management_records",
                    "management_of_change_forms",
                    "impact_assessments",
                ],
            },
        },
    },
    "7": {
        "title": "Support",
        "subclauses": {
            "7.1": {
                "title": "Resources",
                "requirements": [
                    ("Determine and provide the resources needed for the QMS"),
                    ("Consider capabilities and constraints of existing internal resources"),
                    ("Consider what needs to be obtained from external providers"),
                    ("Determine and provide the persons necessary for effective QMS operation"),
                    (
                        "Determine, provide, and maintain the"
                        " infrastructure necessary for process"
                        " operation"
                    ),
                    (
                        "Determine, provide, and maintain the"
                        " environment necessary for process"
                        " operation"
                    ),
                    (
                        "Determine and provide resources needed"
                        " to ensure valid and reliable"
                        " monitoring and measurement results"
                    ),
                    (
                        "Measurement equipment shall be"
                        " calibrated or verified at specified"
                        " intervals"
                    ),
                    ("Measurement equipment shall be identified to determine its status"),
                    ("Measurement equipment shall be safeguarded from adjustments or damage"),
                    (
                        "Determine the knowledge necessary for"
                        " process operation and conformity of"
                        " products and services"
                    ),
                    (
                        "Maintain and make available"
                        " organizational knowledge to the"
                        " necessary extent"
                    ),
                ],
                "evidence_types": [
                    "resource_plans",
                    "infrastructure_records",
                    "calibration_records",
                    "maintenance_records",
                    "knowledge_management_records",
                ],
            },
            "7.2": {
                "title": "Competence",
                "requirements": [
                    (
                        "Determine the necessary competence of"
                        " persons doing work that affects QMS"
                        " performance"
                    ),
                    (
                        "Ensure persons are competent on the"
                        " basis of education, training, or"
                        " experience"
                    ),
                    (
                        "Where applicable, take actions to"
                        " acquire the necessary competence and"
                        " evaluate effectiveness"
                    ),
                    ("Retain documented information as evidence of competence"),
                ],
                "evidence_types": [
                    "competency_matrix",
                    "training_records",
                    "qualification_records",
                    "performance_evaluations",
                ],
            },
            "7.3": {
                "title": "Awareness",
                "requirements": [
                    (
                        "Persons doing work under the"
                        " organization's control shall be aware"
                        " of the quality policy"
                    ),
                    ("Persons shall be aware of relevant quality objectives"),
                    ("Persons shall be aware of their contribution to QMS effectiveness"),
                    (
                        "Persons shall be aware of the"
                        " implications of not conforming with"
                        " QMS requirements"
                    ),
                ],
                "evidence_types": [
                    "awareness_training_records",
                    "communication_records",
                    "induction_records",
                ],
            },
            "7.4": {
                "title": "Communication",
                "requirements": [
                    ("Determine the internal and external communications relevant to the QMS"),
                    ("Determine what to communicate, when, with whom, how, and who communicates"),
                ],
                "evidence_types": [
                    "communication_plan",
                    "meeting_minutes",
                    "internal_memos",
                    "customer_communication_records",
                ],
            },
            "7.5": {
                "title": "Documented information",
                "requirements": [
                    ("QMS shall include documented information required by ISO 9001"),
                    (
                        "QMS shall include documented"
                        " information determined necessary for"
                        " QMS effectiveness"
                    ),
                    (
                        "When creating and updating, ensure"
                        " appropriate identification and"
                        " description"
                    ),
                    "Ensure appropriate format and media",
                    ("Ensure appropriate review and approval for suitability and adequacy"),
                    (
                        "Documented information shall be"
                        " controlled to ensure availability"
                        " and suitability for use"
                    ),
                    ("Documented information shall be adequately protected"),
                    ("Address distribution, access, retrieval, and use"),
                    ("Address storage and preservation including preservation of legibility"),
                    ("Address control of changes including version control"),
                    "Address retention and disposition",
                    (
                        "Documented information of external"
                        " origin shall be identified and"
                        " controlled"
                    ),
                ],
                "evidence_types": [
                    "document_control_procedure",
                    "document_register",
                    "record_retention_schedule",
                    "master_document_list",
                ],
            },
        },
    },
    "8": {
        "title": "Operation",
        "subclauses": {
            "8.1": {
                "title": "Operational planning and control",
                "requirements": [
                    (
                        "Plan, implement, and control the"
                        " processes needed to meet requirements"
                        " for provision of products and services"
                    ),
                    ("Determine requirements for products and services"),
                    (
                        "Establish criteria for processes and"
                        " for acceptance of products and"
                        " services"
                    ),
                    (
                        "Determine resources needed to achieve"
                        " conformity to product and service"
                        " requirements"
                    ),
                    ("Implement control of processes in accordance with the criteria"),
                    (
                        "Determine, maintain, and retain"
                        " documented information to have"
                        " confidence that processes are carried"
                        " out as planned"
                    ),
                    ("Control planned changes and review consequences of unintended changes"),
                    ("Ensure that outsourced processes are controlled"),
                ],
                "evidence_types": [
                    "production_plans",
                    "work_instructions",
                    "process_control_documents",
                    "outsourced_process_controls",
                ],
            },
            "8.2": {
                "title": ("Requirements for products and services"),
                "requirements": [
                    ("Communicate with customers regarding product and service information"),
                    ("Handle enquiries, contracts, or orders including changes"),
                    ("Obtain customer feedback including complaints"),
                    "Handle or control customer property",
                    ("Establish specific requirements for contingency actions when relevant"),
                    (
                        "Determine requirements for products"
                        " and services including applicable"
                        " statutory and regulatory requirements"
                    ),
                    ("Ensure the organization can meet claims for products and services it offers"),
                    ("Conduct review before committing to supply products and services"),
                    (
                        "Ensure contract or order requirements"
                        " differing from those previously"
                        " defined are resolved"
                    ),
                    (
                        "Confirm customer requirements before"
                        " acceptance when not provided in"
                        " documented form"
                    ),
                    ("Retain documented information on results of review and new requirements"),
                    (
                        "Ensure documented information is"
                        " amended when requirements change and"
                        " relevant persons are aware"
                    ),
                ],
                "evidence_types": [
                    "customer_contracts",
                    "order_review_records",
                    "customer_communication_logs",
                    "requirements_review_records",
                ],
            },
            "8.3": {
                "title": ("Design and development of products and services"),
                "requirements": [
                    ("Establish, implement, and maintain a design and development process"),
                    (
                        "Consider the nature, duration, and"
                        " complexity of design and development"
                        " activities"
                    ),
                    (
                        "Consider required process stages"
                        " including applicable design and"
                        " development reviews"
                    ),
                    (
                        "Consider required design and"
                        " development verification and"
                        " validation activities"
                    ),
                    (
                        "Consider responsibilities and"
                        " authorities involved in the design"
                        " and development process"
                    ),
                    ("Consider internal and external resource needs"),
                    ("Consider need for control of interfaces between persons involved"),
                    ("Consider need for involvement of customers and users in the design process"),
                    ("Consider requirements for subsequent provision of products and services"),
                    (
                        "Consider the level of control expected"
                        " by customers and other relevant"
                        " interested parties"
                    ),
                    (
                        "Determine design and development"
                        " inputs including functional and"
                        " performance requirements"
                    ),
                    ("Determine applicable statutory and regulatory requirements"),
                    (
                        "Consider standards or codes of"
                        " practice the organization has"
                        " committed to implement"
                    ),
                    (
                        "Consider potential consequences of"
                        " failure due to the nature of the"
                        " products and services"
                    ),
                    ("Ensure design inputs are adequate, complete, and unambiguous"),
                    ("Resolve conflicting design and development inputs"),
                    (
                        "Apply controls to the design and"
                        " development process to ensure results"
                        " to be achieved are defined"
                    ),
                    ("Conduct reviews, verification, and validation"),
                    (
                        "Take necessary actions on problems"
                        " determined during reviews,"
                        " verification, or validation"
                    ),
                    ("Retain documented information on design and development activities"),
                    ("Ensure design and development outputs meet input requirements"),
                    (
                        "Ensure outputs are adequate for"
                        " subsequent processes for provision"
                        " of products and services"
                    ),
                    (
                        "Include or reference monitoring and"
                        " measuring requirements and acceptance"
                        " criteria"
                    ),
                    (
                        "Specify characteristics of products"
                        " and services essential for intended"
                        " purpose and safe provision"
                    ),
                    (
                        "Identify, review, and control changes"
                        " made during or after design and"
                        " development"
                    ),
                    (
                        "Retain documented information on"
                        " design changes, results of reviews,"
                        " authorization of changes, and"
                        " actions taken"
                    ),
                ],
                "evidence_types": [
                    "design_plans",
                    "design_review_records",
                    "verification_records",
                    "validation_records",
                    "design_change_records",
                    "design_output_documents",
                ],
            },
            "8.4": {
                "title": ("Control of externally provided processes, products and services"),
                "requirements": [
                    (
                        "Ensure externally provided processes,"
                        " products, and services conform to"
                        " requirements"
                    ),
                    (
                        "Determine controls to apply to"
                        " externally provided processes,"
                        " products, and services"
                    ),
                    (
                        "Determine and apply criteria for"
                        " evaluation, selection, monitoring of"
                        " performance, and re-evaluation of"
                        " external providers"
                    ),
                    (
                        "Retain documented information of these"
                        " activities and actions arising from"
                        " evaluations"
                    ),
                    ("Ensure externally provided processes remain within the control of the QMS"),
                    ("Define controls to apply to an external provider and the resulting output"),
                    (
                        "Consider the potential impact on the"
                        " organization's ability to consistently"
                        " meet customer and applicable"
                        " requirements"
                    ),
                    ("Consider the effectiveness of controls applied by the external provider"),
                    (
                        "Determine verification or other"
                        " activities necessary to ensure"
                        " externally provided processes,"
                        " products, and services meet"
                        " requirements"
                    ),
                    (
                        "Communicate to external providers"
                        " requirements for processes, products,"
                        " and services to be provided"
                    ),
                    (
                        "Communicate approval of products and"
                        " services, methods, processes, and"
                        " equipment"
                    ),
                    ("Communicate competence including qualification of persons"),
                    ("Communicate the external provider's interactions with the organization"),
                    ("Communicate control and monitoring of performance to be applied"),
                    (
                        "Communicate verification or validation"
                        " activities the organization or its"
                        " customer intends to perform at the"
                        " external provider's premises"
                    ),
                ],
                "evidence_types": [
                    "approved_supplier_list",
                    "supplier_evaluation_records",
                    "incoming_inspection_records",
                    "supplier_performance_records",
                    "purchase_orders",
                ],
            },
            "8.5": {
                "title": "Production and service provision",
                "requirements": [
                    ("Implement production and service provision under controlled conditions"),
                    (
                        "Ensure availability of documented"
                        " information defining characteristics"
                        " of products and services"
                    ),
                    (
                        "Ensure availability of documented"
                        " information defining activities to be"
                        " performed and results to be achieved"
                    ),
                    ("Ensure use of suitable monitoring and measuring resources"),
                    (
                        "Ensure implementation of monitoring"
                        " and measurement activities at"
                        " appropriate stages"
                    ),
                    (
                        "Ensure use of suitable infrastructure"
                        " and environment for the operation"
                        " of processes"
                    ),
                    ("Ensure appointment of competent persons including required qualifications"),
                    (
                        "Ensure validation and periodic"
                        " revalidation of the ability to"
                        " achieve planned results for processes"
                        " where output cannot be verified by"
                        " subsequent monitoring or measurement"
                    ),
                    ("Implement actions to prevent human error"),
                    ("Implement release, delivery, and post-delivery activities"),
                    (
                        "Use suitable means to identify outputs"
                        " to ensure conformity of products"
                        " and services"
                    ),
                    (
                        "Identify the status of outputs with"
                        " respect to monitoring and measurement"
                        " requirements"
                    ),
                    (
                        "Control the unique identification of"
                        " outputs when traceability is a"
                        " requirement and retain documented"
                        " information"
                    ),
                    (
                        "Care for property belonging to"
                        " customers or external providers while"
                        " under the organization's control"
                    ),
                    (
                        "Identify, verify, protect, and"
                        " safeguard customer or external"
                        " provider property"
                    ),
                    (
                        "Report to the customer or external"
                        " provider when property is lost,"
                        " damaged, or found unsuitable"
                    ),
                    (
                        "Preserve the outputs during production"
                        " and service provision to the extent"
                        " necessary to ensure conformity to"
                        " requirements"
                    ),
                    (
                        "Meet requirements for post-delivery"
                        " activities associated with the"
                        " products and services"
                    ),
                    (
                        "Consider statutory and regulatory"
                        " requirements, potential undesired"
                        " consequences, customer requirements,"
                        " and customer feedback"
                    ),
                    (
                        "Review and control changes for"
                        " production or service provision to"
                        " ensure continuing conformity to"
                        " requirements"
                    ),
                    (
                        "Retain documented information"
                        " describing the results of review of"
                        " changes, persons authorizing the"
                        " change, and any necessary actions"
                    ),
                ],
                "evidence_types": [
                    "work_instructions",
                    "production_records",
                    "traceability_records",
                    "customer_property_logs",
                    "change_control_records",
                    "process_validation_records",
                ],
            },
            "8.6": {
                "title": "Release of products and services",
                "requirements": [
                    (
                        "Implement planned arrangements at"
                        " appropriate stages to verify that"
                        " product and service requirements"
                        " have been met"
                    ),
                    (
                        "Do not release products and services"
                        " to the customer until planned"
                        " arrangements have been satisfactorily"
                        " completed, unless approved by a"
                        " relevant authority and by the customer"
                    ),
                    (
                        "Retain documented information on the"
                        " release of products and services"
                        " including evidence of conformity with"
                        " acceptance criteria"
                    ),
                    (
                        "Retain documented information showing"
                        " traceability to the person(s)"
                        " authorizing the release"
                    ),
                ],
                "evidence_types": [
                    "inspection_records",
                    "test_reports",
                    "release_authorization_records",
                    "certificate_of_conformance",
                ],
            },
            "8.7": {
                "title": "Control of nonconforming outputs",
                "requirements": [
                    (
                        "Ensure outputs that do not conform to"
                        " requirements are identified and"
                        " controlled to prevent unintended use"
                        " or delivery"
                    ),
                    (
                        "Take appropriate action based on the"
                        " nature of the nonconformity and its"
                        " effect on conformity of products"
                        " and services"
                    ),
                    (
                        "Apply actions to nonconforming"
                        " products and services detected after"
                        " delivery or during service provision"
                    ),
                    (
                        "Deal with nonconforming outputs by"
                        " correction, segregation, containment,"
                        " return, or suspension of provision"
                    ),
                    ("Deal with nonconforming outputs by informing the customer"),
                    (
                        "Deal with nonconforming outputs by"
                        " obtaining authorization for acceptance"
                        " under concession"
                    ),
                    ("Verify conformity to requirements when nonconforming outputs are corrected"),
                    (
                        "Retain documented information"
                        " describing the nonconformity, actions"
                        " taken, concessions obtained, and"
                        " authority deciding the action"
                    ),
                ],
                "evidence_types": [
                    "nonconformance_reports",
                    "material_review_board_records",
                    "disposition_records",
                    "concession_records",
                    "corrective_action_records",
                ],
            },
        },
    },
    "9": {
        "title": "Performance Evaluation",
        "subclauses": {
            "9.1": {
                "title": ("Monitoring, measurement, analysis and evaluation"),
                "requirements": [
                    ("Determine what needs to be monitored and measured"),
                    (
                        "Determine the methods for monitoring,"
                        " measurement, analysis, and evaluation"
                        " to ensure valid results"
                    ),
                    ("Determine when monitoring and measuring shall be performed"),
                    (
                        "Determine when results from monitoring"
                        " and measurement shall be analysed"
                        " and evaluated"
                    ),
                    ("Evaluate the performance and effectiveness of the QMS"),
                    ("Retain appropriate documented information as evidence of the results"),
                    (
                        "Monitor customers' perceptions of the"
                        " degree to which their needs and"
                        " expectations have been fulfilled"
                    ),
                    (
                        "Determine the methods for obtaining,"
                        " monitoring, and reviewing this"
                        " information"
                    ),
                    (
                        "Analyse and evaluate appropriate data"
                        " and information arising from"
                        " monitoring and measurement"
                    ),
                    ("Use results of analysis to evaluate conformity of products and services"),
                    ("Use results to evaluate the degree of customer satisfaction"),
                    ("Use results to evaluate the performance and effectiveness of the QMS"),
                    ("Use results to evaluate if planning has been implemented effectively"),
                    (
                        "Use results to evaluate the"
                        " effectiveness of actions taken to"
                        " address risks and opportunities"
                    ),
                    ("Use results to evaluate the performance of external providers"),
                    ("Use results to determine the need for improvements to the QMS"),
                ],
                "evidence_types": [
                    "performance_dashboards",
                    "customer_satisfaction_surveys",
                    "data_analysis_reports",
                    "kpi_records",
                ],
            },
            "9.2": {
                "title": "Internal audit",
                "requirements": [
                    (
                        "Conduct internal audits at planned"
                        " intervals to provide information on"
                        " whether the QMS conforms to the"
                        " organization's own requirements"
                        " and ISO 9001"
                    ),
                    (
                        "Conduct internal audits to verify QMS"
                        " is effectively implemented and"
                        " maintained"
                    ),
                    (
                        "Plan, establish, implement, and"
                        " maintain an audit programme including"
                        " frequency, methods, responsibilities,"
                        " planning requirements, and reporting"
                    ),
                    (
                        "Consider the importance of the"
                        " processes concerned, changes affecting"
                        " the organization, and results of"
                        " previous audits"
                    ),
                    ("Define audit criteria and scope for each audit"),
                    ("Select auditors to ensure objectivity and impartiality of the audit process"),
                    ("Ensure results of audits are reported to relevant management"),
                    ("Take appropriate correction and corrective actions without undue delay"),
                    (
                        "Retain documented information as"
                        " evidence of the implementation of the"
                        " audit programme and audit results"
                    ),
                ],
                "evidence_types": [
                    "audit_programme",
                    "audit_plans",
                    "audit_reports",
                    "audit_findings",
                    "corrective_action_records",
                ],
            },
            "9.3": {
                "title": "Management review",
                "requirements": [
                    (
                        "Top management shall review the QMS"
                        " at planned intervals to ensure its"
                        " continuing suitability, adequacy,"
                        " effectiveness, and alignment with"
                        " strategic direction"
                    ),
                    ("Consider the status of actions from previous management reviews"),
                    ("Consider changes in external and internal issues relevant to the QMS"),
                    (
                        "Consider information on the"
                        " performance and effectiveness of the"
                        " QMS including trends in customer"
                        " satisfaction and feedback"
                    ),
                    ("Consider the extent to which quality objectives have been met"),
                    ("Consider process performance and conformity of products and services"),
                    ("Consider nonconformities and corrective actions"),
                    ("Consider monitoring and measurement results"),
                    "Consider audit results",
                    ("Consider performance of external providers"),
                    "Consider adequacy of resources",
                    ("Consider effectiveness of actions taken to address risks and opportunities"),
                    "Consider opportunities for improvement",
                    (
                        "Management review outputs shall"
                        " include decisions and actions related"
                        " to opportunities for improvement"
                    ),
                    ("Management review outputs shall include any need for changes to the QMS"),
                    ("Management review outputs shall include resource needs"),
                    (
                        "Retain documented information as"
                        " evidence of the results of"
                        " management reviews"
                    ),
                ],
                "evidence_types": [
                    "management_review_minutes",
                    "management_review_action_items",
                    "management_review_presentations",
                ],
            },
        },
    },
    "10": {
        "title": "Improvement",
        "subclauses": {
            "10.1": {
                "title": "General",
                "requirements": [
                    (
                        "Determine and select opportunities for"
                        " improvement and implement necessary"
                        " actions to meet customer requirements"
                        " and enhance customer satisfaction"
                    ),
                    (
                        "Include improving products and"
                        " services to meet requirements and"
                        " address future needs and expectations"
                    ),
                    ("Include correcting, preventing, or reducing undesired effects"),
                    ("Include improving the performance and effectiveness of the QMS"),
                ],
                "evidence_types": [
                    "improvement_project_records",
                    "corrective_action_records",
                    "management_review_minutes",
                ],
            },
            "10.2": {
                "title": ("Nonconformity and corrective action"),
                "requirements": [
                    (
                        "When a nonconformity occurs, including"
                        " any arising from complaints, react to"
                        " the nonconformity and take action to"
                        " control and correct it"
                    ),
                    ("Deal with the consequences of the nonconformity"),
                    (
                        "Evaluate the need for action to"
                        " eliminate the causes of the"
                        " nonconformity so it does not recur"
                        " or occur elsewhere"
                    ),
                    "Review and analyse the nonconformity",
                    ("Determine the causes of the nonconformity"),
                    ("Determine if similar nonconformities exist or could potentially occur"),
                    "Implement any action needed",
                    ("Review the effectiveness of any corrective action taken"),
                    ("Update risks and opportunities determined during planning if necessary"),
                    "Make changes to the QMS if necessary",
                    (
                        "Corrective actions shall be"
                        " appropriate to the effects of the"
                        " nonconformities encountered"
                    ),
                    (
                        "Retain documented information as"
                        " evidence of the nature of the"
                        " nonconformities and subsequent"
                        " actions taken"
                    ),
                    (
                        "Retain documented information as"
                        " evidence of the results of any"
                        " corrective action"
                    ),
                ],
                "evidence_types": [
                    "corrective_action_reports",
                    "root_cause_analysis_records",
                    "effectiveness_verification_records",
                    "nonconformance_logs",
                ],
            },
            "10.3": {
                "title": "Continual improvement",
                "requirements": [
                    ("Continually improve the suitability, adequacy, and effectiveness of the QMS"),
                    (
                        "Consider the results of analysis and"
                        " evaluation and the outputs from"
                        " management review to determine if"
                        " there are needs or opportunities for"
                        " continual improvement"
                    ),
                ],
                "evidence_types": [
                    "improvement_project_records",
                    "trend_analysis_reports",
                    "management_review_minutes",
                    "benchmarking_records",
                ],
            },
        },
    },
}


def get_clause(clause_number: str) -> dict[str, Any] | None:
    """Return the clause data for a given clause number.

    Supports top-level clauses (e.g. ``"4"``) and subclauses
    (e.g. ``"4.1"``).

    Args:
        clause_number: A clause identifier such as
            ``"4"``, ``"4.1"``, ``"8.3"``.

    Returns:
        A dictionary with title, requirements, and
        evidence_types for the requested clause, or ``None``
        if the clause number is not found.
    """
    parts = clause_number.split(".")

    # Top-level clause (e.g. "4", "10")
    top = parts[0]
    top_clause = ISO9001_CLAUSES.get(top)
    if top_clause is None:
        return None

    if len(parts) == 1:
        return cast("dict[str, Any]", top_clause)

    # Subclause (e.g. "4.1", "8.3")
    subclause_key = f"{parts[0]}.{parts[1]}"
    subclauses = top_clause.get("subclauses", {})
    return cast(
        "dict[str, Any] | None",
        subclauses.get(subclause_key),
    )


def list_clauses() -> list[tuple[str, str]]:
    """Return a list of ``(clause_number, title)`` pairs.

    Covers all clauses and subclauses. The list is ordered by
    clause number, top-level first then subclauses.

    Returns:
        A sorted list of ``(clause_number, title)`` tuples.
    """
    result: list[tuple[str, str]] = []
    for clause_num in sorted(ISO9001_CLAUSES, key=lambda k: int(k)):
        clause = ISO9001_CLAUSES[clause_num]
        result.append((clause_num, clause["title"]))
        subclauses = clause.get("subclauses", {})
        for sub_num in sorted(
            subclauses,
            key=lambda k: list(map(int, k.split("."))),
        ):
            result.append((sub_num, subclauses[sub_num]["title"]))
    return result
