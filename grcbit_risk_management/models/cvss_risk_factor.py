# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, _

_logger = logging.getLogger(__name__)


def _action_open_risk_factors(record, relation_field, assessment_type):
    record.ensure_one()
    action = record.env['ir.actions.actions']._for_xml_id('grcbit_risk_management.risk_factor_action')
    action['domain'] = [(relation_field, '=', record.id)]
    action['context'] = {
        'default_' + relation_field: record.id,
        'default_risk_assessment_type': assessment_type,
    }
    return action


class RiskFactorInh(models.Model):
    _inherit = 'risk.factor'

    risk_assessment_type = fields.Selection(
        [
            ('it_system', 'IT System'),
            ('process', 'Process'),
            ('vendor', 'Vendor'),
        ],
        string="Risk Assessment Type",
    )
    business_process_id = fields.Many2one('business.process', string='Business Process')
    third_party_id = fields.Many2one('third.party', string='Third Party')
    score = fields.Float(string="Score", digits=(1,1))
    vector = fields.Char(string="Vector")
    taxonomy_threat_ids = fields.Many2one('taxonomy.threat.resource', string="Taxonomy Threat Sources", help="Threat sources that can be considered by organizations in identifying assumptions for risk assessments")
    adversary_cap_ids = fields.Many2one('characteristics.adversary.capability', string="Characteristics Adversary Capability")
    adversary_intent_ids = fields.Many2one('characteristics.adversary.intent', string="Characteristics Adversary Intent")
    adversary_target_ids = fields.Many2one('characteristics.adversary.targeting', string="Characteristics Adversary Targeting")
    range_effect_ids = fields.Many2one('range.effect.non.adversarial', string="Range Effect non Adversarial")
    adversial_theat_ids = fields.Many2one('adversarial.threat.events', string="Adversarial Threat Events")
    non_adversarial_ids = fields.Many2one('non.adversarial.threat.events', string="Non Adversarial Threat Events")
    relevenace_event_ids = fields.Many2one('relevance.threat.events', string="Relevance Threat Events")
    threat_source_type = fields.Selection([('adversarial','Adversarial'),('non_adversarial','Non-Adversarial')])
    common_vulnerability_exposure_ids = fields.One2many('risk.factor.vulnerability.management', 'risk_factor_id', string='Risk Factor')


class ThirdParty(models.Model):
    _inherit = 'third.party'

    def action_open_risk_factors(self):
        return _action_open_risk_factors(self, 'third_party_id', 'vendor')


class ItInventory(models.Model):
    _inherit = 'it.inventory'

    def action_open_risk_factors(self):
        return _action_open_risk_factors(self, 'it_inventory_id', 'it_system')


class BusinessProcess(models.Model):
    _inherit = 'business.process'

    def action_open_risk_factors(self):
        return _action_open_risk_factors(self, 'business_process_id', 'process')