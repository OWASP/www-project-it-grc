# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, _

_logger = logging.getLogger(__name__)

class RiskFactorInh(models.Model):
    _inherit = 'risk.factor'

    risk_assessment_type = fields.Selection(
        [
            ('it', 'IT'),
            ('process', 'Process'),
            ('vendor', 'Vendor'),
        ],
        string="Risk Assessment Type",
    )
    business_process_id = fields.Many2one('business.process', string='Business Process')
    third_party_id = fields.Many2one('third.party', string='Third Party')
    score = fields.Float(string="Score", digits=(1,1))
    vector = fields.Char(string="Vector")


class ThirdParty(models.Model):
    _inherit = 'third.party'

    def action_open_risk_factors(self):
        self.ensure_one()
        action = self.env['ir.actions.actions']._for_xml_id('grcbit_risk_management.risk_factor_action')
        action['domain'] = [('third_party_id', '=', self.id)]
        action['context'] = {
            'default_third_party_id': self.id,
            'default_risk_assessment_type': 'vendor',
        }
        return action