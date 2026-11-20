from odoo import fields, models


class OrganizationalProfile(models.Model):
    _inherit = 'organizational.profile'

    isms_raci_ids = fields.One2many('isms.raci', 'profile_id', string='ISMS RACI')
    isms_kpi_ids = fields.One2many('isms.kpi', 'profile_id', string='ISMS KPIs')


class IsmsRaci(models.Model):
    _name = 'isms.raci'
    _description = 'ISMS RACI'
    _rec_name = 'role'

    profile_id = fields.Many2one('organizational.profile', required=True, ondelete='cascade', index=True)
    responsible = fields.Many2one('hr.employee', required=True)
    role = fields.Text(required=True)
    description = fields.Text()


class IsmsKpi(models.Model):
    _name = 'isms.kpi'
    _description = 'ISMS KPI'

    profile_id = fields.Many2one('organizational.profile', required=True, ondelete='cascade', index=True)
    name = fields.Char(required=True)
    description = fields.Text()
    formula = fields.Text()
    purpose = fields.Text()
    responsible = fields.Many2one('hr.employee')
    target = fields.Char()
    periodicity = fields.Char()
