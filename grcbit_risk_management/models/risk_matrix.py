# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.fields import Domain

MATRIX_PARAM = 'grcbit_risk_management.risk_matrix_level'


class RiskMatrixLevelMixin(models.AbstractModel):
    _name = 'risk.matrix.level.mixin'
    _description = 'Risk matrix level'

    matrix_size = fields.Integer(
        default=3,
        required=True,
        help='3 means the level belongs to the 3x3 matrix. 5 means it is only used on the 5x5 matrix.',
    )

    @api.model
    def _risk_matrix_size(self):
        raw = self.env['ir.config_parameter'].sudo().get_param(MATRIX_PARAM, '3')
        return 5 if str(raw) == '5' else 3

    @api.model
    def _search(self, domain, *args, **kwargs):
        if not self.env.context.get('risk_matrix_all'):
            size = self._risk_matrix_size()
            domain = Domain(domain) & (
                Domain('matrix_size', '<=', size) | Domain('matrix_size', '=', False)
            )
        return super()._search(domain, *args, **kwargs)

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        if 'matrix_size' in fields_list and not values.get('matrix_size'):
            values['matrix_size'] = self._risk_matrix_size()
        return values

    @api.model
    def _default_level_values(self):
        return []

    @api.model
    def _ensure_default_levels(self):
        rows = self._default_level_values()
        if not rows:
            return
        Level = self.with_context(risk_matrix_all=True, active_test=False)
        existing_values = set(Level.search([]).mapped('value'))
        existing_names = set(Level.search([]).mapped('name'))
        for value, name, description, matrix_size in rows:
            if value in existing_values or name in existing_names:
                continue
            self.with_context(risk_matrix_all=True).create({
                'name': name,
                'value': value,
                'description': description,
                'matrix_size': matrix_size,
            })


class RiskMatrixSetting(models.TransientModel):
    _name = 'risk.matrix.setting'
    _description = 'Risk Matrix Level'

    risk_matrix_level = fields.Selection(
        selection=[
            ('3', '3x3'),
            ('5', '5x5'),
        ],
        string='Risk Matrix Level',
        required=True,
        default='3',
    )

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        raw = self.env['ir.config_parameter'].sudo().get_param(MATRIX_PARAM, '3')
        values['risk_matrix_level'] = '5' if str(raw) == '5' else '3'
        return values

    def action_apply(self):
        self.ensure_one()
        self.env['ir.config_parameter'].sudo().set_param(
            MATRIX_PARAM, self.risk_matrix_level)
        return {'type': 'ir.actions.act_window_close'}
