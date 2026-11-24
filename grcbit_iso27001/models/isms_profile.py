from odoo import fields, models


class OrganizationalProfile(models.Model):
    _inherit = 'organizational.profile'

    it_asset_ids = fields.Many2many(
        'it.inventory', 'org_profile_it_inventory_rel', 'profile_id', 'asset_id',
        string='IT Assets')
    process_ids = fields.Many2many(
        'business.process', 'org_profile_business_process_rel', 'profile_id', 'process_id',
        string='Business Processes')
    third_party_ids = fields.Many2many(
        'third.party', 'org_profile_third_party_rel', 'profile_id', 'third_party_id',
        string='Third Parties / Vendors')
    data_inventory_ids = fields.Many2many(
        'data.inventory', 'org_profile_data_inventory_rel', 'profile_id', 'data_id',
        string='Data and Information')
    physical_location_ids = fields.Many2many(
        'physical.location', 'org_profile_physical_location_rel', 'profile_id', 'location_id',
        string='Physical Locations')
    isms_raci_ids = fields.One2many('isms.raci', 'profile_id', string='ISMS RACI')
    isms_kpi_ids = fields.One2many('isms.kpi', 'profile_id', string='ISMS KPIs')


class IsmsRaci(models.Model):
    _name = 'isms.raci'
    _description = 'ISMS RACI'
    _rec_name = 'role'

    profile_id = fields.Many2one('organizational.profile', required=True, ondelete='cascade', index=True)
    responsible = fields.Char(required=True)
    role = fields.Text(required=True)
    raci_assignment_ids = fields.Many2many('isms.raci.assignment', string='RACI Assignments')
    description = fields.Text()


class IsmsRaciAssignment(models.Model):
    _name = 'isms.raci.assignment'
    _description = 'ISMS RACI Assignment'
    _order = 'id'

    name = fields.Char(required=True, translate=True)


class IsmsKpi(models.Model):
    _name = 'isms.kpi'
    _description = 'ISMS KPI'

    profile_id = fields.Many2one('organizational.profile', required=True, ondelete='cascade', index=True)
    name = fields.Char(required=True)
    description = fields.Text()
    formula = fields.Text()
    purpose = fields.Text()
    responsible = fields.Many2one('hr.employee')
    company_objective_ids = fields.Many2many('company.objective', string='Company Objectives')
    target = fields.Char()
    periodicity = fields.Selection([
        ('Monthly', 'Monthly'),
        ('Bi-monthly', 'Bi-monthly'),
        ('Quarterly', 'Quarterly'),
        ('Tri-annual', 'Tri-annual'),
        ('Semi-annual', 'Semi-annual'),
        ('Annual', 'Annual'),
    ])
