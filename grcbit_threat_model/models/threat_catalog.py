# -*- coding: utf-8 -*-
"""Threat modeling catalog models."""

from odoo import fields, models


class ThreatApplicability(models.Model):
    _name = "grcbit.threat.applicability"
    _description = "Threat Catalog Applicability"
    _order = "sequence, code"

    name = fields.Char(required=True, translate=True)
    code = fields.Selection(
        [
            ("it_system", "IT System"),
            ("processes", "Processes"),
            ("vendor", "Vendor"),
            ("ai_system", "AI System"),
        ],
        required=True,
        index=True,
    )
    description = fields.Text(translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("grcbit_threat_applicability_code_uniq", "unique(code)", "Applicability code must be unique."),
    ]


class ThreatFramework(models.Model):
    _name = "grcbit.threat.framework"
    _description = "Threat Modeling Framework"
    _order = "publisher, name, version"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    publisher = fields.Char(required=True)
    version = fields.Char(required=True)
    publication_date = fields.Date()
    url = fields.Char()
    scope = fields.Text(translate=True)
    active = fields.Boolean(default=True)
    reference_ids = fields.One2many(
        "grcbit.threat.reference", "framework_id", string="References"
    )

    _sql_constraints = [
        ("grcbit_threat_framework_code_uniq", "unique(code)", "Framework code must be unique."),
    ]


class ThreatReference(models.Model):
    _name = "grcbit.threat.reference"
    _description = "Threat Framework Reference"
    _order = "framework_id, code"

    name = fields.Char(required=True, translate=True)
    framework_id = fields.Many2one(
        "grcbit.threat.framework", required=True, ondelete="cascade", index=True
    )
    code = fields.Char(required=True, index=True)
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
    )
    description = fields.Text(translate=True)
    url = fields.Char()
    active = fields.Boolean(default=True)

    _sql_constraints = [
        (
            "grcbit_threat_reference_framework_code_uniq",
            "unique(framework_id, code)",
            "Reference code must be unique within a framework.",
        ),
    ]


class ThreatComponent(models.Model):
    _name = "grcbit.threat.component"
    _description = "Threat Model Component"
    _order = "layer, code"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    layer = fields.Selection(
        [
            ("governance", "Governance"),
            ("data", "Data"),
            ("model", "Model"),
            ("application", "Application"),
            ("agent", "Agent"),
            ("tool", "Tools and Integrations"),
            ("infrastructure", "Infrastructure"),
            ("operations", "Operations and Monitoring"),
            ("human", "Human Interaction"),
        ],
        required=True,
    )
    description = fields.Text(translate=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("grcbit_threat_component_code_uniq", "unique(code)", "Component code must be unique."),
    ]


class ThreatSource(models.Model):
    _name = "grcbit.threat.source"
    _description = "Threat Source"
    _order = "source_kind, code"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    source_kind = fields.Selection(
        [("adversarial", "Adversarial"), ("non_adversarial", "Non-adversarial")],
        required=True,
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
    )
    description = fields.Text(translate=True)
    default_capability_score = fields.Float(default=50.0)
    default_intent_score = fields.Float(default=50.0)
    default_targeting_score = fields.Float(default=50.0)
    default_range_of_effect_score = fields.Float(default=50.0)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("grcbit_threat_source_code_uniq", "unique(code)", "Threat source code must be unique."),
        (
            "grcbit_threat_source_score_range",
            "check(default_capability_score >= 0 AND default_capability_score <= 100 "
            "AND default_intent_score >= 0 AND default_intent_score <= 100 "
            "AND default_targeting_score >= 0 AND default_targeting_score <= 100 "
            "AND default_range_of_effect_score >= 0 AND default_range_of_effect_score <= 100)",
            "Default source scores must be between 0 and 100.",
        ),
    ]


class ThreatEvent(models.Model):
    _name = "grcbit.threat.event"
    _description = "Threat Event"
    _order = "event_type, tactic, code"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    event_type = fields.Selection(
        [("adversarial", "Adversarial"), ("non_adversarial", "Non-adversarial")],
        required=True,
        index=True,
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
            ("failure", "Non-adversarial Failure"),
            ("governance", "Governance and Assurance"),
        ],
        required=True,
        index=True,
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
    )
    description = fields.Text(required=True, translate=True)
    threat_action = fields.Text(translate=True)
    target = fields.Text(translate=True)
    preconditions = fields.Text(translate=True)
    immediate_consequence = fields.Text(translate=True)
    potential_impacts = fields.Text(translate=True)
    detection_signals = fields.Text(translate=True)
    recommended_controls = fields.Text(translate=True)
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
    )
    evidence_maturity = fields.Selection(
        [
            ("observed", "Observed in Incidents"),
            ("demonstrated", "Demonstrated by Research or Red Teaming"),
            ("theoretical", "Theoretical or Emerging"),
        ],
        default="demonstrated",
        required=True,
    )
    applicability_ids = fields.Many2many(
        "grcbit.threat.applicability",
        "grcbit_threat_event_applicability_rel",
        "event_id",
        "applicability_id",
        string="Applicable Assessment Types",
        required=True,
    )
    component_ids = fields.Many2many(
        "grcbit.threat.component",
        "grcbit_threat_event_component_rel",
        "event_id",
        "component_id",
        string="Components",
    )
    reference_ids = fields.Many2many(
        "grcbit.threat.reference",
        "grcbit_threat_event_reference_rel",
        "event_id",
        "reference_id",
        string="Framework References",
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("grcbit_threat_event_code_uniq", "unique(code)", "Threat event code must be unique."),
    ]


class ThreatScenario(models.Model):
    _name = "grcbit.threat.scenario"
    _description = "Threat Scenario"
    _order = "scenario_type, code"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    scenario_type = fields.Selection(
        [
            ("adversarial", "Adversarial"),
            ("non_adversarial", "Non-adversarial"),
            ("mixed", "Mixed"),
        ],
        required=True,
        index=True,
    )
    description = fields.Text(required=True, translate=True)
    entry_condition = fields.Text(translate=True)
    assumptions = fields.Text(translate=True)
    trust_boundaries = fields.Text(translate=True)
    expected_outcome = fields.Text(translate=True)
    business_impacts = fields.Text(translate=True)
    detection_strategy = fields.Text(translate=True)
    response_strategy = fields.Text(translate=True)
    applicability_ids = fields.Many2many(
        "grcbit.threat.applicability",
        "grcbit_threat_scenario_applicability_rel",
        "scenario_id",
        "applicability_id",
        string="Applicable Assessment Types",
        required=True,
    )
    component_ids = fields.Many2many(
        "grcbit.threat.component",
        "grcbit_threat_scenario_component_rel",
        "scenario_id",
        "component_id",
        string="Components",
    )
    reference_ids = fields.Many2many(
        "grcbit.threat.reference",
        "grcbit_threat_scenario_reference_rel",
        "scenario_id",
        "reference_id",
        string="Framework References",
    )
    step_ids = fields.One2many(
        "grcbit.threat.scenario.step", "scenario_id", string="Scenario Steps"
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("grcbit_threat_scenario_code_uniq", "unique(code)", "Threat scenario code must be unique."),
    ]


class ThreatScenarioStep(models.Model):
    _name = "grcbit.threat.scenario.step"
    _description = "Threat Scenario Step"
    _order = "scenario_id, sequence, id"

    name = fields.Char(required=True, translate=True)
    scenario_id = fields.Many2one(
        "grcbit.threat.scenario", required=True, ondelete="cascade", index=True
    )
    sequence = fields.Integer(default=10, required=True)
    event_id = fields.Many2one(
        "grcbit.threat.event", required=True, ondelete="restrict", index=True
    )
    description = fields.Text(translate=True)
    transition_condition = fields.Text(translate=True)
    trust_boundary = fields.Char(translate=True)
    expected_evidence = fields.Text(translate=True)

    _sql_constraints = [
        (
            "grcbit_threat_scenario_step_sequence_uniq",
            "unique(scenario_id, sequence)",
            "Step sequence must be unique within a scenario.",
        ),
    ]
