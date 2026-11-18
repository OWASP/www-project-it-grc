# -*- coding: utf-8 -*-
"""Integration of the threat catalog with risk factors."""

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


SUPPORTED_ASSESSMENT_TYPES = {"it_system", "process", "vendor", "ai_system"}


class RiskFactor(models.Model):
    _inherit = "risk.factor"

    risk_assessment_type = fields.Selection(
        selection_add=[("ai_system", "AI System")],
        ondelete={"ai_system": "set null"},
    )
    threat_applicability_code = fields.Char(
        compute="_compute_threat_applicability_code",
    )
    threat_event_ids = fields.Many2many(
        "grcbit.threat.event",
        "grcbit_risk_factor_threat_event_rel",
        "risk_factor_id",
        "event_id",
        string="Applicable Threat Events",
        domain="[('active', '=', True), ('applicability_ids.code', '=', threat_applicability_code)]",
        help="Only events applicable to the selected risk assessment type are available.",
    )
    threat_scenario_ids = fields.Many2many(
        "grcbit.threat.scenario",
        "grcbit_risk_factor_threat_scenario_rel",
        "risk_factor_id",
        "scenario_id",
        string="Applicable Threat Scenarios",
        domain="[('active', '=', True), ('applicability_ids.code', '=', threat_applicability_code)]",
        help="Only scenarios applicable to the selected risk assessment type are available.",
    )
    taxonomy_threat_ids = fields.Many2one(
        "taxonomy.threat.resource",
        string="Taxonomy Threat Sources",
        help="Threat sources that can be considered by organizations in identifying assumptions for risk assessments",
    )
    adversary_cap_ids = fields.Many2one(
        "characteristics.adversary.capability", string="Characteristics Adversary Capability"
    )
    adversary_intent_ids = fields.Many2one(
        "characteristics.adversary.intent", string="Characteristics Adversary Intent"
    )
    adversary_target_ids = fields.Many2one(
        "characteristics.adversary.targeting", string="Characteristics Adversary Targeting"
    )
    range_effect_ids = fields.Many2one(
        "range.effect.non.adversarial", string="Range Effect non Adversarial"
    )
    adversial_theat_ids = fields.Many2one(
        "adversarial.threat.events", string="Adversarial Threat Events"
    )
    non_adversarial_ids = fields.Many2one(
        "non.adversarial.threat.events", string="Non Adversarial Threat Events"
    )
    relevenace_event_ids = fields.Many2one(
        "relevance.threat.events", string="Relevance Threat Events"
    )
    threat_source_type = fields.Selection(
        [("adversarial", "Adversarial"), ("non_adversarial", "Non-Adversarial")]
    )

    @api.depends("risk_assessment_type")
    def _compute_threat_applicability_code(self):
        for record in self:
            record.threat_applicability_code = (
                "processes"
                if record.risk_assessment_type == "process"
                else record.risk_assessment_type
            )

    @api.onchange("risk_assessment_type")
    def _onchange_risk_assessment_type_filter_threat_catalogs(self):
        for record in self:
            assessment_type = record.threat_applicability_code
            if assessment_type not in {"it_system", "processes", "vendor", "ai_system"}:
                record.threat_event_ids = [(5, 0, 0)]
                record.threat_scenario_ids = [(5, 0, 0)]
                continue
            record.threat_event_ids = record.threat_event_ids.filtered(
                lambda event: assessment_type in event.applicability_ids.mapped("code")
            )
            record.threat_scenario_ids = record.threat_scenario_ids.filtered(
                lambda scenario: assessment_type in scenario.applicability_ids.mapped("code")
            )

    @api.constrains("risk_assessment_type", "threat_event_ids", "threat_scenario_ids")
    def _check_threat_catalog_applicability(self):
        for record in self:
            assessment_type = record.threat_applicability_code
            if not record.threat_event_ids and not record.threat_scenario_ids:
                continue
            if assessment_type not in {"it_system", "processes", "vendor", "ai_system"}:
                raise ValidationError(
                    _("Threat catalogs are available only for IT system, process, vendor, or AI system assessments.")
                )
            invalid_events = record.threat_event_ids.filtered(
                lambda event: assessment_type not in event.applicability_ids.mapped("code")
            )
            invalid_scenarios = record.threat_scenario_ids.filtered(
                lambda scenario: assessment_type not in scenario.applicability_ids.mapped("code")
            )
            if invalid_events or invalid_scenarios:
                invalid_names = invalid_events.mapped("name") + invalid_scenarios.mapped("name")
                raise ValidationError(
                    _(
                        "The following threat catalog entries do not apply to assessment type '%(assessment_type)s': %(entries)s",
                        assessment_type=record.risk_assessment_type,
                        entries=", ".join(invalid_names),
                    )
                )
