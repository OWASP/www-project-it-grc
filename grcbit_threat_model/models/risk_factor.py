# -*- coding: utf-8 -*-
"""Integration of the internal threat catalog with risk factors."""

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


APPLICABILITY_BY_ASSESSMENT_TYPE = {
    "it_system": "it_system",
    "process": "processes",
    "vendor": "vendor",
    "ai_system": "ai_system",
    "physical_location": "physical_location",
}


class RiskFactor(models.Model):
    _inherit = "risk.factor"

    risk_assessment_type = fields.Selection(
        selection_add=[("ai_system", "AI System")],
        ondelete={"ai_system": "set null"},
        help="Assessment category used to scope risk analysis. Supported catalog values are it_system, process, vendor, ai_system, and physical_location; process remains the base value and maps internally to the processes applicability label.",
    )
    threat_applicability_code = fields.Char(
        compute="_compute_threat_applicability_code",
        help="Computed internal catalog filter corresponding to the assessment type. It maps process to processes only for filtering; it is not a relation to a process or any other external record.",
    )
    threat_event_ids = fields.Many2many(
        "grcbit.threat.event",
        "grcbit_risk_factor_threat_event_rel",
        "risk_factor_id",
        "event_id",
        string="Applicable Threat Events",
        domain="[('active', '=', True), ('applicability_ids.code', '=', threat_applicability_code)]",
        help="Internal catalog threat events selected for this risk factor. Choose active events whose internal applicability label matches the assessment type; use them to assess threat relevance, likelihood, and impact under NIST SP 800-30.",
    )
    threat_scenario_ids = fields.Many2many(
        "grcbit.threat.scenario",
        "grcbit_risk_factor_threat_scenario_rel",
        "risk_factor_id",
        "scenario_id",
        string="Applicable Threat Scenarios",
        domain="[('active', '=', True), ('applicability_ids.code', '=', threat_applicability_code)]",
        help="Internal catalog threat scenarios selected for this risk factor. Choose active scenarios whose internal applicability label matches the assessment type; use their event sequences to analyze likelihood, impact, and treatment.",
    )

    @api.depends("risk_assessment_type")
    def _compute_threat_applicability_code(self):
        for record in self:
            record.threat_applicability_code = APPLICABILITY_BY_ASSESSMENT_TYPE.get(
                record.risk_assessment_type, False
            )

    @api.onchange("risk_assessment_type")
    def _onchange_risk_assessment_type_filter_threat_catalogs(self):
        for record in self:
            applicability_code = APPLICABILITY_BY_ASSESSMENT_TYPE.get(
                record.risk_assessment_type
            )
            if not applicability_code:
                record.threat_event_ids = [(5, 0, 0)]
                record.threat_scenario_ids = [(5, 0, 0)]
                continue
            record.threat_event_ids = record.threat_event_ids.filtered(
                lambda event: event.active
                and applicability_code in event.applicability_ids.mapped("code")
            )
            record.threat_scenario_ids = record.threat_scenario_ids.filtered(
                lambda scenario: scenario.active
                and applicability_code in scenario.applicability_ids.mapped("code")
            )

    @api.constrains("risk_assessment_type", "threat_event_ids", "threat_scenario_ids")
    def _check_threat_catalog_applicability(self):
        for record in self:
            if not record.threat_event_ids and not record.threat_scenario_ids:
                continue
            applicability_code = APPLICABILITY_BY_ASSESSMENT_TYPE.get(
                record.risk_assessment_type
            )
            if not applicability_code:
                raise ValidationError(
                    _(
                        "Threat catalog entries require an IT system, process, vendor, AI system, or physical location assessment type."
                    )
                )
            invalid_events = record.threat_event_ids.filtered(
                lambda event: not event.active
                or applicability_code not in event.applicability_ids.mapped("code")
            )
            invalid_scenarios = record.threat_scenario_ids.filtered(
                lambda scenario: not scenario.active
                or applicability_code not in scenario.applicability_ids.mapped("code")
            )
            if invalid_events or invalid_scenarios:
                invalid_names = invalid_events.mapped("name") + invalid_scenarios.mapped(
                    "name"
                )
                raise ValidationError(
                    _(
                        "The following threat catalog entries are inactive or do not apply to assessment type '%(assessment_type)s': %(entries)s",
                        assessment_type=record.risk_assessment_type,
                        entries=", ".join(invalid_names),
                    )
                )
