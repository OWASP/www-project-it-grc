# -*- coding: utf-8 -*-
from odoo import fields, models

class ThreatApplicability(models.Model):
    _name = "grcbit.threat.applicability"
    _description = "Threat Model Applicability"
    _order = "sequence, code"

    name = fields.Char(
        required=True,
        help="Human-readable name for an internal applicability label. Enter a concise assessment category; the label filters catalog records and never links to an external business record.",
    )
    code = fields.Selection(
        [
            ("it_system", "IT System"),
            ("processes", "Processes"),
            ("vendor", "Vendor"),
            ("ai_system", "AI System"),
            ("physical_location", "Physical Location"),
        ],
        required=True,
        index=True,
        help="Stable internal filter code for applicable threat events and scenarios. Use it_system, processes, vendor, ai_system, or physical_location; these are labels only and are not relationships to systems, processes, or suppliers.",
    )
    description = fields.Text(
        help="Explain which kinds of risks the internal label covers. Describe assessment scope and threat-model use without identifying or linking an external system, process, or supplier.",
    )
    sequence = fields.Integer(
        default=10,
        help="Ordering value for displaying applicability labels. Enter a small integer to place commonly used labels earlier in catalog selection.",
    )
    active = fields.Boolean(
        default=True,
        help="Controls whether this internal applicability label is available for catalog filtering. Archive a label to stop offering it without creating an external business-model relationship.",
    )

    _sql_constraints = [
        ("grcbit_threat_applicability_code_uniq", "unique(code)", "Applicability code must be unique."),
    ]


class ThreatFramework(models.Model):
    _name = "grcbit.threat.framework"
    _description = "Threat Model Framework"
    _order = "publisher, name, version"

    name = fields.Char(
        required=True,
        help="Official or commonly used framework name. Enter the title used to identify the method or knowledge base in threat-model and risk-analysis records.",
    )
    code = fields.Char(
        required=True,
        index=True,
        help="Short stable framework identifier, such as NIST-800-30, ATT&CK, ATLAS, STRIDE, or OWASP. It supports catalog search and consistent framework attribution.",
    )
    publisher = fields.Char(
        required=True,
        help="Organization responsible for publishing or maintaining the framework. Enter the authoritative publisher used to assess the source and governance context.",
    )
    version = fields.Char(
        required=True,
        help="Framework revision, release, or edition. Record the version used to keep threat analysis reproducible and aligned with the cited guidance.",
    )
    publication_date = fields.Date(
        help="Publication or release date for this framework edition. Use the date associated with the source version applied during risk analysis.",
    )
    url = fields.Char(
        help="Canonical public URL for the framework. Enter a stable publisher or project link so analysts can verify the guidance used.",
    )
    scope = fields.Text(
        help="Summarize the framework's purpose and threat-model role. For example, NIST SP 800-30 structures threat sources, events, relevance, likelihood, impact, and risk analysis; MITRE ATT&CK and ATLAS describe adversary tactics and techniques; OWASP LLM and Agentic cover application and autonomous-agent risks; NIST AI RMF organizes Govern, Map, Measure, and Manage; ISO/IEC 42001 and 23894 guide AI governance and risk management; STRIDE supports component, interface, trust-boundary, and data-flow analysis.",
    )
    active = fields.Boolean(
        default=True,
        help="Controls whether this framework is available for new catalog references. Archive retired or superseded entries while preserving their historical context.",
    )
    reference_ids = fields.One2many(
        "grcbit.threat.reference",
        "framework_id",
        string="References",
        help="Internal catalog references published by this framework. Use these citations to connect threat events and scenarios to applicable tactics, controls, or guidance.",
    )


class ThreatReference(models.Model):
    _name = "grcbit.threat.reference"
    _description = "Threat Model Reference"
    _order = "framework_id, code"

    name = fields.Char(
        required=True,
        help="Title of the cited technique, control, category, or guidance item. Enter the source's recognizable name for use in threat analysis and traceability.",
    )
    framework_id = fields.Many2one(
        "grcbit.threat.framework",
        required=True,
        ondelete="restrict",
        index=True,
        help="Internal framework that publishes this reference. Select the catalog framework used to interpret the cited item in risk analysis.",
    )
    code = fields.Char(
        required=True,
        index=True,
        help="Source identifier for the reference, such as an ATT&CK technique, ATLAS technique, OWASP risk code, STRIDE category, or NIST AI RMF function. Use the exact source notation for traceability.",
    )
    reference_type = fields.Selection(
        [
            ("tactic", "Tactic"),
            ("technique", "Technique"),
            ("risk", "Risk"),
            ("function", "Function"),
            ("category", "Category"),
            ("requirement", "Requirement or Guidance"),
            ("method", "Method"),
        ],
        required=True,
        default="category",
        help="Classification of the cited framework item, such as tactic, technique, risk, function, requirement, or method. Use it to organize references during threat modeling and risk analysis.",
    )
    description = fields.Text(
        help="Explain the reference's meaning and relevance to threat events or scenarios. Include enough context to support selection and risk-analysis traceability.",
    )
    url = fields.Char(
        help="Canonical URL for the cited framework item. Enter a stable source link so analysts can validate the reference and its current wording.",
    )
    active = fields.Boolean(
        default=True,
        help="Controls whether this reference is offered for new threat-model catalog entries. Archive retired references while retaining existing analysis history.",
    )


class ThreatComponent(models.Model):
    _name = "grcbit.threat.component"
    _description = "Threat Model Component"
    _order = "layer, code"

    name = fields.Char(
        required=True,
        help="Name of an architectural or operational component used in threat analysis. Enter a reusable component category, not a reference to an external system or record.",
    )
    code = fields.Char(
        required=True,
        index=True,
        help="Stable short identifier for the component category. Use a concise value to support consistent catalog references and analysis searches.",
    )
    layer = fields.Selection(
        [
            ("governance", "Governance"),
            ("data", "Data"),
            ("model", "Model"),
            ("application", "Application"),
            ("agent", "Agent"),
            ("identity", "Identity"),
            ("tool", "Tools and Integrations"),
            ("infrastructure", "Infrastructure"),
            ("operations", "Operations and Monitoring"),
            ("human", "Human Interaction"),
        ],
        required=True,
        index=True,
        help="Architectural or operational layer used to group components for threat modeling. Choose the closest layer to organize STRIDE analysis across components, interfaces, trust boundaries, and data flows.",
    )
    description = fields.Text(
        help="Describe the component category and its typical security or safety boundary. Use this context to identify applicable threat events without linking to a live system or other external record.",
    )
    active = fields.Boolean(
        default=True,
        help="Controls whether this component category is available for new catalog entries. Archive obsolete categories without removing historical threat analysis.",
    )


class ThreatSource(models.Model):
    _name = "grcbit.threat.source"
    _description = "Threat Source"
    _order = "source_kind, code"

    name = fields.Char(
        required=True,
        help="Human-readable threat-source category used in risk analysis. Enter a reusable actor or non-adversarial source type, not an external person or business record.",
    )
    code = fields.Char(
        required=True,
        index=True,
        help="Stable identifier for the threat-source category. Use a concise code to support consistent reference from threat-analysis material.",
    )
    source_kind = fields.Selection(
        [
            ("adversarial", "Adversarial"),
            ("non_adversarial", "Non-adversarial"),
        ],
        required=True,
        index=True,
        help="Indicates whether the source acts with hostile intent or represents an accidental, structural, or environmental cause. NIST SP 800-30 uses threat-source characterization to structure risk analysis.",
    )
    actor_type = fields.Selection(
        [
            ("external", "External Actor"),
            ("insider", "Insider"),
            ("supplier", "Supplier or Supply Chain"),
            ("user", "User"),
            ("process", "Process or Change"),
            ("technology", "Technology or Infrastructure"),
            ("environment", "Environment"),
        ],
        required=True,
        help="Classifies the general origin of the threat source. Choose an actor or cause category to support threat-source analysis; the supplier label is text classification only and is not a relationship to a supplier record.",
    )
    description = fields.Text(
        help="Describe typical capabilities, motivations, or failure conditions for the source category. Use it to inform NIST SP 800-30 threat-source and event analysis.",
    )
    default_capability_score = fields.Float(
        default=50.0,
        help="Optional relative capability rating for adversarial-source analysis. Enter a value from 0 to 100, where higher values indicate greater ability to execute relevant threat events; treat it as an analytical estimate, not a measured fact.",
    )
    default_intent_score = fields.Float(
        default=50.0,
        help="Optional relative intent rating for adversarial-source analysis. Enter a value from 0 to 100, where higher values indicate stronger motivation to pursue relevant objectives.",
    )
    default_targeting_score = fields.Float(
        default=50.0,
        help="Optional relative targeting rating for adversarial-source analysis. Enter a value from 0 to 100, where higher values indicate stronger likelihood that this source would select the assessed context.",
    )
    default_range_of_effect_score = fields.Float(
        default=50.0,
        help="Optional default range-of-effect rating for the source category. Enter a value from 0 to 100 to describe the potential scope of consequences; use it as an initial NIST SP 800-30 analysis input and tailor it to assessment evidence.",
    )
    active = fields.Boolean(
        default=True,
        help="Controls whether this source category is available for new threat analysis. Archive categories that are no longer maintained while preserving existing references.",
    )


class ThreatEvent(models.Model):
    _name = "grcbit.threat.event"
    _description = "Threat Event"
    _order = "event_type, tactic, code"

    name = fields.Char(
        required=True,
        help="Concise name of an atomic threat event. Enter an observable action or occurrence that can be assessed for relevance, likelihood, and impact under NIST SP 800-30.",
    )
    code = fields.Char(
        required=True,
        index=True,
        help="Stable identifier for this threat event. Use a unique catalog code to support scenario steps and repeatable risk-analysis references.",
    )
    event_type = fields.Selection(
        [
            ("adversarial", "Adversarial"),
            ("non_adversarial", "Non-adversarial"),
        ],
        required=True,
        index=True,
        help="Classifies the event as intentionally hostile or non-malicious. This distinction supports NIST SP 800-30 analysis of threat sources and events.",
    )
    tactic = fields.Selection(
        [
            ("reconnaissance", "Reconnaissance"),
            ("resource_development", "Resource Development"),
            ("initial_access", "Initial Access"),
            ("persistence", "Persistence"),
            ("privilege_escalation", "Privilege Escalation"),
            ("defense_evasion", "Defense Evasion"),
            ("credential_access", "Credential Access"),
            ("discovery", "Discovery"),
            ("execution", "Execution"),
            ("collection", "Collection"),
            ("lateral_movement", "Lateral Movement"),
            ("command_control", "Command and Control"),
            ("exfiltration", "Exfiltration"),
            ("impact", "Impact"),
            ("discovery", "Discovery"),
            ("failure", "Non-adversarial Failure"),
            ("governance", "Governance and Assurance"),
        ],
        required=True,
        index=True,
        help="Tactic, objective, or event category associated with the threat event. Where applicable, use MITRE ATT&CK or ATLAS tactic language to support adversary-behavior analysis.",
    )
    lifecycle_stage = fields.Selection(
        [
            ("design", "Design"),
            ("data", "Data Acquisition and Preparation"),
            ("development", "Development and Training"),
            ("evaluation", "Evaluation"),
            ("deployment", "Deployment"),
            ("operation", "Operation"),
            ("retirement", "Retirement"),
            ("cross_lifecycle", "Cross-lifecycle"),
        ],
        required=True,
        default="operation",
        help="Lifecycle stage in which the event may occur. Select the stage that best supports risk analysis and NIST AI RMF Map and Manage activities.",
    )
    description = fields.Text(
        help="Explain the event mechanism and threat context. Provide a clear basis for assessing event relevance, likelihood, and potential impact under NIST SP 800-30.",
    )
    threat_action = fields.Text(
        help="Describe the action or occurrence that realizes the event. Use specific, testable wording to support scenario construction and evidence-based likelihood analysis.",
    )
    target = fields.Text(
        help="Describe the component categories, interfaces, data, or functions that may be affected. Treat this as catalog text; it does not identify or link to an external business record.",
    )
    preconditions = fields.Text(
        help="Describe conditions that must exist for the event to be plausible. Use architecture, trust-boundary, data-flow, and operational assumptions to assess relevance.",
    )
    immediate_consequence = fields.Text(
        help="Describe the first security, safety, quality, or governance effect if the event occurs. This supports consequence and impact analysis.",
    )
    potential_impacts = fields.Text(
        help="List plausible downstream impacts such as confidentiality, integrity, availability, privacy, safety, compliance, financial, or operational harm. Use these outcomes to structure NIST SP 800-30 impact analysis.",
    )
    detection_signals = fields.Text(
        help="Describe observable evidence that may indicate the event. Use these signals to assess monitoring coverage, detection confidence, and risk-treatment needs.",
    )
    recommended_controls = fields.Text(
        help="Summarize preventive, detective, or corrective safeguards relevant to the event. Treat these as analysis prompts and map them to the applicable governance and control framework.",
    )
    relevance_default = fields.Selection(
        [
            ("confirmed", "Confirmed"),
            ("expected", "Expected"),
            ("anticipated", "Anticipated"),
            ("predicted", "Predicted"),
            ("possible", "Possible"),
            ("not_applicable", "Not Applicable"),
        ],
        default="possible",
        required=True,
        help="Suggested initial relevance of this event before assessment-specific evidence is considered. NIST SP 800-30 uses relevance to determine whether a threat event warrants further likelihood and impact analysis.",
    )
    evidence_maturity = fields.Selection(
        [
            ("observed", "Observed in Incidents"),
            ("demonstrated", "Demonstrated by Research or Red Teaming"),
            ("theoretical", "Theoretical or Emerging"),
        ],
        default="demonstrated",
        required=True,
        help="Indicates the maturity of evidence supporting this catalog event. Use it to distinguish a theoretical event from documented, observed, or demonstrated behavior during risk analysis.",
    )
    applicability_ids = fields.Many2many(
        "grcbit.threat.applicability",
        "grcbit_threat_event_applicability_rel",
        "event_id",
        "applicability_id",
        string="Applicabilities",
        required=True,
        help="Internal applicability labels that filter this event for an assessment category. Values such as processes are labels only and do not link to a process, system, or supplier record.",
    )
    component_ids = fields.Many2many(
        "grcbit.threat.component",
        "grcbit_threat_event_component_rel",
        "event_id",
        "component_id",
        string="Components",
        help="Internal component categories associated with this event. Use them to support STRIDE component, interface, trust-boundary, and data-flow analysis without linking to an external system.",
    )
    reference_ids = fields.Many2many(
        "grcbit.threat.reference",
        "grcbit_threat_event_reference_rel",
        "event_id",
        "reference_id",
        string="References",
        help="Internal framework references that provide evidence or classification for this event. Use NIST, ATT&CK, ATLAS, OWASP, AI RMF, ISO, or STRIDE sources as appropriate to the analysis.",
    )
    active = fields.Boolean(
        default=True,
        help="Controls whether this event is available for new risk assessments. Archive retired catalog entries while retaining their framework and scenario history.",
    )

    _sql_constraints = [
        ("grcbit_threat_event_code_uniq", "unique(code)", "Threat event code must be unique."),
    ]


class ThreatScenario(models.Model):
    _name = "grcbit.threat.scenario"
    _description = "Threat Scenario"
    _order = "scenario_type, code"

    name = fields.Char(
        required=True,
        help="Concise name for a coherent threat scenario. Describe a plausible sequence of events that can be assessed for relevance, likelihood, and impact under NIST SP 800-30.",
    )
    code = fields.Char(
        required=True,
        index=True,
        help="Stable identifier for this scenario. Use a unique catalog code for repeatable analysis, reporting, and links to its ordered event steps.",
    )
    scenario_type = fields.Selection(
        [
            ("adversarial", "Adversarial"),
            ("non_adversarial", "Non-adversarial"),
            ("mixed", "Mixed"),
        ],
        required=True,
        index=True,
        help="Classifies the scenario as intentionally hostile or non-malicious. Use this to structure threat-source and event analysis consistently with NIST SP 800-30.",
    )
    description = fields.Text(
        required=True,
        help="Describe how the scenario unfolds, including relevant actors or causes, boundaries, and outcomes. Keep it evidence-oriented so analysts can assess plausibility and likelihood.",
    )
    entry_condition = fields.Text(
        help="Describe the conditions under which the scenario begins. Use architecture, access, data, operational, or governance evidence to determine applicability and event relevance.",
    )
    assumptions = fields.Text(
        help="Record assumptions that bound the scenario analysis. State uncertainties explicitly so risk likelihood and impact conclusions can be revisited when evidence changes.",
    )
    trust_boundaries = fields.Text(
        help="Describe the trust boundaries crossed or affected by the scenario. Use this information for STRIDE component, interface, trust-boundary, and data-flow analysis.",
    )
    expected_outcome = fields.Text(
        help="Describe the expected state or outcome if the scenario proceeds. Use it to connect the ordered events to risk treatment and impact analysis.",
    )
    business_impacts = fields.Text(
        help="Describe plausible harms if the scenario succeeds, including confidentiality, integrity, availability, privacy, safety, compliance, financial, or operational impact for NIST SP 800-30 analysis.",
    )
    detection_strategy = fields.Text(
        help="Describe evidence and telemetry that could reveal scenario progression. Use it to evaluate detection coverage and inform NIST AI RMF Measure and Manage activities.",
    )
    response_strategy = fields.Text(
        help="Summarize containment, recovery, evidence-preservation, and assurance actions relevant to the scenario. Use them as risk-treatment prompts, not as a substitute for an approved response plan.",
    )
    applicability_ids = fields.Many2many(
        "grcbit.threat.applicability",
        "grcbit_threat_scenario_applicability_rel",
        "scenario_id",
        "applicability_id",
        string="Applicabilities",
        required=True,
        help="Internal applicability labels that filter this scenario for an assessment category. Values such as processes are labels only and never establish a relationship to a process, system, or supplier record.",
    )
    component_ids = fields.Many2many(
        "grcbit.threat.component",
        "grcbit_threat_scenario_component_rel",
        "scenario_id",
        "component_id",
        string="Components",
        help="Internal component categories involved in the scenario. Use these to reason about STRIDE components, interfaces, trust boundaries, and data flows without linking to external records.",
    )
    reference_ids = fields.Many2many(
        "grcbit.threat.reference",
        "grcbit_threat_scenario_reference_rel",
        "scenario_id",
        "reference_id",
        string="References",
        help="Internal framework references that support the scenario narrative or event sequence. Use citations from NIST, ATT&CK, ATLAS, OWASP, AI RMF, ISO, or STRIDE for traceable analysis.",
    )
    step_ids = fields.One2many(
        "grcbit.threat.scenario.step",
        "scenario_id",
        string="Steps",
        help="Ordered internal threat events that form this scenario. Use atomic steps to make assumptions, likelihood, impacts, and control coverage assessable.",
    )
    active = fields.Boolean(
        default=True,
        help="Controls whether this scenario is available for new risk assessments. Archive outdated scenarios while retaining their analysis history.",
    )

    _sql_constraints = [
        ("grcbit_threat_scenario_code_uniq", "unique(code)", "Threat scenario code must be unique."),
    ]


class ThreatScenarioStep(models.Model):
    _name = "grcbit.threat.scenario.step"
    _description = "Threat Scenario Step"
    _order = "scenario_id, sequence, id"

    name = fields.Char(
        required=True,
        help="Concise description of this step in the scenario sequence. Enter the action or state transition that helps analysts understand scenario progression.",
    )
    scenario_id = fields.Many2one(
        "grcbit.threat.scenario",
        required=True,
        ondelete="cascade",
        index=True,
        help="Internal scenario that contains this step. Select the catalog scenario so its event sequence can be reviewed as a coherent risk-analysis narrative.",
    )
    sequence = fields.Integer(
        default=10,
        required=True,
        help="Position of this step in the scenario. Enter increasing values to preserve the intended chronological or causal event order.",
    )
    event_id = fields.Many2one(
        "grcbit.threat.event",
        required=True,
        ondelete="restrict",
        help="Atomic internal catalog event realized by this step. Select the event that supports relevance, likelihood, and impact analysis for the scenario.",
    )
    description = fields.Text(
        help="Explain how the linked event occurs at this point in the scenario. Include context necessary to distinguish the step from the general catalog event.",
    )
    transition_condition = fields.Text(
        help="Describe the condition or state transition that enables or prevents the next scenario step. This supports causal ordering and scenario-likelihood reasoning.",
    )
    trust_boundary = fields.Char(
        help="Name the trust boundary crossed or affected by this step. Use a concise description to support STRIDE component and data-flow analysis.",
    )
    expected_evidence = fields.Text(
        help="List evidence that would confirm or disprove this step, such as logs, tests, observations, or documented assumptions. Use it to ground NIST SP 800-30 analysis.",
    )

    _sql_constraints = [
        (
            "grcbit_threat_scenario_step_sequence_uniq",
            "unique(scenario_id, sequence)",
            "Step sequence must be unique within a scenario.",
        ),
    ]
