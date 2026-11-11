# -*- coding: utf-8 -*-

import logging
import random as r

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class DataClassification(models.Model):
    _name = 'data.classification'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Classification'
    

    name = fields.Char(string=_('Data Classification'), required=True, help="Categorizing data based on its sensitivity, importance, and predefined criteria.", tracking=True)
    description = fields.Text(string=_('Description'), required=True, help="Categorizing data based on its sensitivity, importance, and predefined criteria.", tracking=True)
    data_inventory_count = fields.Integer(string=_("Data Asset Count"))
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The data classification name already exists."),
    )

    @api.model
    def web_read_group(self, domain, groupby, aggregates=(), limit=None, offset=0, order=None, **kwargs):
        res = super().web_read_group(domain, groupby, aggregates, limit=limit, offset=offset, order=order, **kwargs)
        for i in self.env['data.classification'].search([]):
            data_assets = self.env['data.inventory'].search([('data_classification_id', 'in', [i.id] )])
            self.env['data.classification'].sudo().search([('id','=',i.id)]).sudo().write({'data_inventory_count':len(data_assets)})
        return res

class ItEnvironment(models.Model):
    _name = 'it.environment'
    _description = 'IT Environment'
    _order = 'name'

    name = fields.Char(string="Name", required=True, translate=True)
    active = fields.Boolean(default=True)
    _unique_name = models.Constraint(
        'UNIQUE (name)',
        _("The IT environment name already exists."),
    )


class ItInventory(models.Model):
    _name = 'it.inventory'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'IT Inventory'

    name = fields.Char(string=_('System Name'), required=True, tracking=True)
    description = fields.Text(string=_('Description'), required=True, tracking=True)
    environment = fields.Many2one('it.environment', string=_('Enviroment'), required=True,
                                  ondelete='restrict', tracking=True)
    users_qty = fields.Integer(string=_('User Quantity'), tracking=True)
    attachment = fields.Many2many('ir.attachment', string=_("Attachment"), tracking=True)
    data_inventory_count = fields.Integer(string=_("Data Asset Count"))
    active = fields.Boolean(default=True)
    tcp_inventory_ids = fields.One2many('it_inventory.tcp_ports.grc', 'it_inventory_id', string="Unassigned TCP Ports")
    it_component_ids = fields.One2many('it.inventory.it.component','it_inventory_id',string='IT Component', auto_join=True)

    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The IT system name already exists."),
    )

    @api.model
    def web_read_group(self, domain, groupby, aggregates=(), limit=None, offset=0, order=None, **kwargs):
        res = super().web_read_group(domain, groupby, aggregates, limit=limit, offset=offset, order=order, **kwargs)
        for i in self.env['it.inventory'].search([]):
            data_assets = self.env['data.inventory.it.inventory'].search([('it_inventory_id', 'in', [i.id] )])
            self.env['it.inventory'].sudo().search([('id','=',i.id)]).sudo().write({'data_inventory_count':len(data_assets)})
        return res
    
class DataInventory(models.Model):
    _name = 'data.inventory'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Inventory'

    name = fields.Char(string=_('Asset Name'), required=True, tracking=True)
    owner = fields.Many2one('hr.employee', string="Data Asset Owner", tracking=True)
    description = fields.Text(string=_('Description'), required=True, tracking=True)
    data_classification_id = fields.Many2one('data.classification', help="Categorizing data based on its sensitivity, importance, and predefined criteria.", string=_('Data Classification'), required=True, tracking=True)
    data_inventory_business_process_ids = fields.One2many('data.inventory.business.process', 'data_inventory_id', string='Business Process', auto_join=True, tracking=True)
    data_inventory_third_party_ids = fields.One2many('data.inventory.third.party', 'data_inventory_id', string='Supplier', auto_join=True, tracking=True)
    data_inventory_security_requirement_ids = fields.One2many('data.inventory.security.requirement','data_inventory_id', string='Security Requirement', auto_join=True, tracking=True)
    data_inventory_it_inventory_ids = fields.One2many('data.inventory.it.inventory','data_inventory_id', string='IT Inventory', auto_join=True, tracking=True)
    retention_period = fields.Selection([
        ('na','N/A (Not applicable)'),
        ('1y','1 year'),
        ('2y','2 years'),
        ('3y','3 years'),
        ('4y','4 years'),
        ('5y','5 years'),
        ('6y','6 years'),
        ('7y','7 years'),
        ('8y','8 years'),
        ('9y','9 years'),
        ('10y','10 years'),
        ('11y','11 years'),
        ('12y','12 years'),
        ('13y','13 years'),
        ('14y','14 years'),
        ('15y','15 years'),
        ], required=True, help="Amount of time an organization keeps certain types of data before deleting or archiving it.")
    rpo_value = fields.Float(string=_('RPO Value'), help="Numerical value for the recovery point objective duration.")
    rpo_unit = fields.Selection([
        ('minutes', 'Minutes'),
        ('hours', 'Hours'),
        ('days', 'Days'),
        ('weeks', 'Weeks'),
        ], string=_('RPO Unit'), default='hours', help="Time unit for the recovery point objective duration.")
    rpo_total_hours = fields.Float(string=_('RPO Total Hours'), compute='_compute_rpo_total_hours', store=True, help="Recovery point objective expressed in total hours.")
    attachment = fields.Many2many('ir.attachment', string=_("Attachment"), required=True, tracking=True)
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The data inventory name already exists."),
    )

    @api.model
    def get_data(self):
        """Returns data to the tiles of dashboard"""
        it_system = self.env['it.inventory'].search([])
        third_party = self.env['third.party'].search([])
        _logger.info("THIRDPATY"+str(len(third_party)))
        return {
            'it_system': len(it_system),
            'third_party': len(third_party),
        }

    @api.depends('rpo_value', 'rpo_unit')
    def _compute_rpo_total_hours(self):
        """Convert the RPO duration into total hours for easier reporting."""
        unit_factors = {
            'minutes': 1.0 / 60.0,
            'hours': 1.0,
            'days': 24.0,
            'weeks': 24.0 * 7.0,
        }
        for record in self:
            value = record.rpo_value or 0.0
            factor = unit_factors.get(record.rpo_unit, 1.0)
            record.rpo_total_hours = value * factor

class ThirdParty(models.Model):
    _name = 'third.party'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _decription = 'Third-Party'

    name = fields.Char(string=_('Third Party Vendor'), required=True, help="Organizations that do not directly interact with customers or business data consumers.", tracking=True)
    description = fields.Text(string=_('Description'), required=True, help="Organizations that do not directly interact with customers or business data consumers.", tracking=True)
    attachment = fields.Many2many('ir.attachment', string=_("Attachment"), tracking=True)
    data_inventory_count = fields.Integer(string=_("Data Asset Count"))
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The third party name already exists."),
    )

    @api.model
    def web_read_group(self, domain, groupby, aggregates=(), limit=None, offset=0, order=None, **kwargs):
        res = super().web_read_group(domain, groupby, aggregates, limit=limit, offset=offset, order=order, **kwargs)
        for i in self.env['third.party'].search([]):
            _logger.info('grcbitdebug:' + str(i))
            data_assets = self.env['data.inventory.third.party'].search([('third_party_id', 'in', [i.id] )])
            self.env['third.party'].sudo().search([('id','=',i.id)]).sudo().write({'data_inventory_count':len(data_assets)})
        return res

class BusinessProcess(models.Model):
    _name = 'business.process'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = 'process_name'

    process_name = fields.Char(string="Process Name", required=True, tracking=True)
    process_owner = fields.Many2one('hr.employee', string="Process Owner", tracking=True)
    description = fields.Text(string="Description", tracking=True)
    data_inventory_count = fields.Integer(string=_("Data Asset Count"))
    active = fields.Boolean(default=True)

    @api.model
    def web_read_group(self, domain, groupby, aggregates=(), limit=None, offset=0, order=None, **kwargs):
        res = super().web_read_group(domain, groupby, aggregates, limit=limit, offset=offset, order=order, **kwargs)
        for i in self.env['business.process'].search([]):
            data_assets = self.env['data.inventory.business.process'].search([('business_process_id', 'in', [i.id] )])
            self.env['business.process'].sudo().search([('id','=',i.id)]).sudo().write({'data_inventory_count':len(data_assets)})
        return res
        
class DataInventorySecurityRequirement(models.Model):
    _name = 'data.inventory.security.requirement'
    _rec_name = 'security_requirement'
    data_inventory_id = fields.Many2one('data.inventory', string='Data Inventory')
    security_requirement = fields.Char(string='Security Requirement')
    description = fields.Text(string='Description')

class DataInventoryBusinessProcess(models.Model):
    _name = 'data.inventory.business.process'
    _rec_name = 'business_process_id'
    data_inventory_id = fields.Many2one('data.inventory', string='Data Inventory')
    business_process_id = fields.Many2one('business.process', string='Business Process')
    description = fields.Text(string='Description')
    rto_value = fields.Float(string=_('RTO Value'), help="Numerical value for the recovery time objective duration.")
    rto_unit = fields.Selection([
        ('minutes', 'Minutes'),
        ('hours', 'Hours'),
        ('days', 'Days'),
        ('weeks', 'Weeks'),
        ], string=_('RTO Unit'), default='hours', help="Time unit for the recovery time objective duration.")
    rto_total_hours = fields.Float(string=_('RTO Total Hours'), compute='_compute_rto_total_hours', store=True, help="Recovery time objective expressed in total hours.")

    @api.depends('rto_value', 'rto_unit')
    def _compute_rto_total_hours(self):
        """Convert the RTO duration into total hours for easier reporting."""
        unit_factors = {
            'minutes': 1.0 / 60.0,
            'hours': 1.0,
            'days': 24.0,
            'weeks': 24.0 * 7.0,
        }
        for record in self:
            value = record.rto_value or 0.0
            factor = unit_factors.get(record.rto_unit, 1.0)
            record.rto_total_hours = value * factor


class DataInventoryThirdParty(models.Model):
    _name = 'data.inventory.third.party'
    _rec_name = 'third_party_id'
    data_inventory_id = fields.Many2one('data.inventory', string='Data Inventory')
    third_party_id = fields.Many2one('third.party', string='Supplier')
    description = fields.Text(string='Description')

class DataInventoryItInventory(models.Model):
    _name = 'data.inventory.it.inventory'
    _rec_name = 'it_inventory_id'
    data_inventory_id = fields.Many2one('data.inventory', string='Data Inventory')
    it_inventory_id = fields.Many2one('it.inventory', string='IT Inventory')
    description = fields.Text(string='Description')
    rto_value = fields.Float(string=_('RTO Value'), help="Numerical value for the recovery time objective duration.")
    rto_unit = fields.Selection([
        ('minutes', 'Minutes'),
        ('hours', 'Hours'),
        ('days', 'Days'),
        ('weeks', 'Weeks'),
        ], string=_('RTO Unit'), default='hours', help="Time unit for the recovery time objective duration.")
    rto_total_hours = fields.Float(string=_('RTO Total Hours'), compute='_compute_rto_total_hours', store=True, help="Recovery time objective expressed in total hours.")

    @api.depends('rto_value', 'rto_unit')
    def _compute_rto_total_hours(self):
        """Convert the RTO duration into total hours for easier reporting."""
        unit_factors = {
            'minutes': 1.0 / 60.0,
            'hours': 1.0,
            'days': 24.0,
            'weeks': 24.0 * 7.0,
        }
        for record in self:
            value = record.rto_value or 0.0
            factor = unit_factors.get(record.rto_unit, 1.0)
            record.rto_total_hours = value * factor

class ItInventoryItComponent(models.Model):
    _name = 'it.inventory.it.component'
    _rec_name = 'it_component_id'
    it_inventory_id = fields.Many2one('it.inventory', string='IT Asset', tracking=True)
    it_component_id = fields.Many2one('it.components', string='IT Component', tracking=True)
    tcp_inventory_ids = fields.One2many('it_inventory.tcp_ports.grc', 'it_inventory_component_id', string="TCP Ports")
    ip = fields.Char(string=_('IP'), tracking=True)
    url = fields.Char(string=_('URL'), tracking=True)
    is_cloud = fields.Boolean(string=_('Cloud Hosted?'), required=True, tracking=True)
    description = fields.Text(string='Description', tracking=True)
    responsible = fields.Many2one('hr.employee', string="Responsible", tracking=True)
    color = fields.Integer(string="Color", default=lambda x: x.default_color())

    def default_color(self):
        x = r.randrange(11)
        if x <= 11 or x > 0:
            return x


class ItComponents(models.Model):
    _name ='it.components'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Name", tracking=True, translate=True)
    description = fields.Text(string="Description", tracking=True, translate=True)
    it_inventory_count = fields.Integer(string="IT Inventory Count")
    active = fields.Boolean(default=True)

    _unique_name = models.Constraint(
        'UNIQUE (name)',
        'IT Component name already exist.!',
    )

    
    @api.model
    def web_read_group(self, domain, groupby, aggregates=(), limit=None, offset=0, order=None, **kwargs):
        res = super().web_read_group(domain, groupby, aggregates, limit=limit, offset=offset, order=order, **kwargs)
        for i in self.env['it.components'].search([]):
            data_assets = self.env['it.inventory.it.component'].search([('it_component_id', 'in', [i.id] )])
            self.env['it.components'].sudo().search([('id','=',i.id)]).sudo().write({'it_inventory_count':len(data_assets)})
        return res

class TCPPorts(models.Model):
    _name = 'tcp.ports'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Name", tracking=True, translate=True)
    description = fields.Text(string="Description", tracking=True, translate=True)
    it_inventory_count = fields.Integer(string="IT Inventory Count")
    active = fields.Boolean(default=True)

    _unique_name = models.Constraint(
        'UNIQUE (name)',
        'TCP Port name already exist.!',
    )

    
    @api.model
    def web_read_group(self, domain, groupby, aggregates=(), limit=None, offset=0, order=None, **kwargs):
        res = super().web_read_group(domain, groupby, aggregates, limit=limit, offset=offset, order=order, **kwargs)
        for i in self.env['tcp.ports'].search([]):
            data_assets = self.env['it_inventory.tcp_ports.grc'].search([('tcp_ports_id', 'in', [i.id] )])
            systems = data_assets.mapped('it_inventory_component_id.it_inventory_id') | data_assets.filtered(
                lambda port: not port.it_inventory_component_id
            ).mapped('it_inventory_id')
            self.env['tcp.ports'].sudo().search([('id','=',i.id)]).sudo().write({'it_inventory_count':len(systems)})
        return res

class TCPJustification(models.Model):
    _name = 'it_inventory.tcp_ports.grc'
    _rec_name = 'tcp_ports_id'
    tcp_ports_id = fields.Many2one('tcp.ports', string="TCP Port")
    tcp_port_description = fields.Text(
        related='tcp_ports_id.description', string="Description",
    )
    it_inventory_id = fields.Many2one('it.inventory', string="IT System")
    it_inventory_component_id = fields.Many2one(
        'it.inventory.it.component', string="IT Component", ondelete='restrict',
    )
    business_justification = fields.Text(string="Bussiness justification")
    is_open = fields.Boolean(string="Is open", default=True)
    color = fields.Integer(string="Color", default=lambda x: x.default_color())

    def write(self, vals):
        if vals.get('it_inventory_component_id'):
            component = self.env['it.inventory.it.component'].browse(vals['it_inventory_component_id']).exists()
            if not component:
                raise ValidationError(_("The selected IT component does not exist."))
            system_id = vals.get('it_inventory_id')
            for port in self:
                legacy_system_id = port.it_inventory_id.id or system_id
                if legacy_system_id and legacy_system_id != component.it_inventory_id.id:
                    raise ValidationError(_("The component must belong to the same IT system as the unassigned port."))
            vals = dict(vals, it_inventory_id=False)
        return super().write(vals)

    @api.constrains('it_inventory_id', 'it_inventory_component_id')
    def _check_inventory_link(self):
        for port in self:
            if not port.it_inventory_id and not port.it_inventory_component_id:
                raise ValidationError(_("A TCP port must belong to an IT component or an IT system."))
            if port.it_inventory_id and port.it_inventory_component_id:
                raise ValidationError(_("A TCP port cannot belong to both an IT system and an IT component."))

    def default_color(self):
        x = r.randrange(11)
        if x <= 11 or x > 0:
            return x


class ResPartnerInh(models.Model):
    _inherit = 'res.partner'

    signup_expiration = fields.Datetime(groups="base.group_erp_manager,grcbit_base.group_grc_admin")
    signup_token = fields.Char(groups="base.group_erp_manager,grcbit_base.group_grc_admin")
    signup_type = fields.Char(groups="base.group_erp_manager,grcbit_base.group_grc_admin")