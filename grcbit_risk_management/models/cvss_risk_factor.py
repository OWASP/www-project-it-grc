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
    common_vulnerability_exposure_ids = fields.Many2many(
        'common.vulnerability.exposure',
        'risk_factor_common_vulnerability_exposure_rel',
        'risk_factor_id',
        'vulnerability_id',
        string='CVEs',
    )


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