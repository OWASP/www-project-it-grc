# -*- coding: utf-8 -*-

import logging
import random as r

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


def _open_related_record(record):
    if not record:
        raise UserError(record.env._("Select a related record before opening it."))
    record.ensure_one()
    return {
        'type': 'ir.actions.act_window',
        'name': record.display_name,
        'res_model': record._name,
        'res_id': record.id,
        'views': [(False, 'form')],
        'target': 'current',
    }


class DataClassification(models.Model):
    _name = 'data.classification'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Classification'
    

    name = fields.Char(string=_('Data Classification'), required=True, help="Categorizing data based on its sensitivity, importance, and predefined criteria.", tracking=True, translate=True)
    description = fields.Text(string=_('Description'), required=True, help="Categorizing data based on its sensitivity, importance, and predefined criteria.", tracking=True, translate=True)
    color = fields.Integer(compute='_compute_color')
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The data classification name already exists."),
    )

    def _compute_color(self):
        for record in self:
            record.color = record.id if isinstance(record.id, int) else 0

class ItEnvironment(models.Model):
    _name = 'it.environment'
    _description = 'IT Environment'
    _order = 'name'

    name = fields.Char(string="IT Environment", required=True, translate=True)
    active = fields.Boolean(default=True)
    _unique_name = models.Constraint(
        'UNIQUE (name)',
        _("The IT environment name already exists."),
    )


class ItInventory(models.Model):
    _name = 'it.inventory'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'IT Inventory'

    name = fields.Char(string=_('IT System'), required=True, tracking=True)
    description = fields.Text(string=_('Description'), required=True, tracking=True)
    environment = fields.Many2one('it.environment', string=_('Enviroment'), required=True,
                                  ondelete='restrict', tracking=True)
    responsible = fields.Many2one('res.users', string='Responsible', tracking=True)
    users_qty = fields.Integer(string=_('User Quantity'), tracking=True)
    attachment = fields.Many2many('ir.attachment', string=_("Attachment"), tracking=True)
    active = fields.Boolean(default=True)
    tcp_inventory_ids = fields.One2many('it_inventory.tcp_ports.grc', 'it_inventory_id', string="Unassigned TCP Ports")
    it_component_ids = fields.One2many('it.inventory.it.component','it_inventory_id',string='IT Component')

    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The IT system name already exists."),
    )

    @api.constrains('users_qty')
    def _check_users_qty(self):
        for record in self:
            if record.users_qty < 0:
                raise ValidationError(_("User Quantity cannot be negative."))

class DataInventory(models.Model):
    _name = 'data.inventory'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Inventory'

    name = fields.Char(string=_('Data Asset'), required=True, tracking=True)
    owner = fields.Many2one('res.users', string="Data Asset Owner", tracking=True)
    description = fields.Text(string=_('Description'), required=True, tracking=True)
    data_classification_id = fields.Many2one('data.classification', help="Categorizing data based on its sensitivity, importance, and predefined criteria.", string=_('Data Classification'), required=True, tracking=True)
    data_classification_color = fields.Integer(related='data_classification_id.color')
    data_inventory_business_process_ids = fields.One2many('data.inventory.business.process', 'data_inventory_id', string='Business Process', tracking=True)
    data_inventory_third_party_ids = fields.One2many('data.inventory.third.party', 'data_inventory_id', string='Supplier', tracking=True)
    physical_location_ids = fields.Many2many('physical.location', string='Physical Locations')
    data_inventory_physical_location_ids = fields.One2many(
        'data.inventory.physical.location', 'data_inventory_id', string='Physical Locations',
    )
    data_inventory_security_requirement_ids = fields.One2many('data.inventory.security.requirement','data_inventory_id', string='Security Requirement', tracking=True)
    data_inventory_it_inventory_ids = fields.One2many('data.inventory.it.inventory','data_inventory_id', string='IT Inventory', tracking=True)
    attachment = fields.Many2many('ir.attachment', string=_("Attachment"), required=True, tracking=True)
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The data inventory name already exists."),
    )

    def _sync_physical_location_links(self):
        Link = self.env['data.inventory.physical.location'].with_context(skip_location_sync=True)
        for inventory in self:
            links = inventory.data_inventory_physical_location_ids
            locations = inventory.physical_location_ids
            retained = links.filtered(lambda link: link.physical_location_id in locations)
            (links - retained).with_context(skip_location_sync=True).unlink()
            missing = locations - retained.mapped('physical_location_id')
            if missing:
                Link.create([{'data_inventory_id': inventory.id, 'physical_location_id': location.id}
                             for location in missing])

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if not self.env.context.get('skip_location_sync'):
            records._sync_physical_location_links()
        return records

    def write(self, vals):
        result = super().write(vals)
        if 'physical_location_ids' in vals and not self.env.context.get('skip_location_sync'):
            self._sync_physical_location_links()
        return result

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

class ThirdParty(models.Model):
    _name = 'third.party'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Third-Party'

    name = fields.Char(string='Vendor', required=True, help="Organizations that do not directly interact with customers or business data consumers.", tracking=True)
    description = fields.Text(string=_('Description'), required=True, help="Organizations that do not directly interact with customers or business data consumers.", tracking=True)
    website = fields.Char(string="Website", tracking=True)
    point_of_contact = fields.Char(string="Vendor Email", tracking=True)
    attachment = fields.Many2many('ir.attachment', string=_("Attachment"), tracking=True)
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The third party name already exists."),
    )


class PhysicalLocation(models.Model):
    _name = 'physical.location'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Physical Location'

    name = fields.Char(string='Physical Location', required=True, tracking=True)
    description = fields.Text(required=True, tracking=True)
    point_of_contact = fields.Many2one('res.users', string='Point of Contact', tracking=True)
    legacy_point_of_contact = fields.Char(string='Previous Contact', readonly=True)
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        'The physical location name already exists.',
    )

    def action_open_details(self):
        self.ensure_one()
        return _open_related_record(self)


class BusinessProcess(models.Model):
    _name = 'business.process'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = 'process_name'

    process_name = fields.Char(string="Business Process", required=True, tracking=True)
    process_owner = fields.Many2one('res.users', string="Process Owner", tracking=True)
    description = fields.Text(string="Description", tracking=True)
    active = fields.Boolean(default=True)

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

    def action_open_related_record(self):
        self.ensure_one()
        return _open_related_record(self.business_process_id)

class DataInventoryThirdParty(models.Model):
    _name = 'data.inventory.third.party'
    _rec_name = 'third_party_id'
    data_inventory_id = fields.Many2one('data.inventory', string='Data Inventory')
    third_party_id = fields.Many2one('third.party', string='Supplier')
    description = fields.Text(string='Description')

    def action_open_related_record(self):
        self.ensure_one()
        return _open_related_record(self.third_party_id)


class DataInventoryPhysicalLocation(models.Model):
    _name = 'data.inventory.physical.location'
    _description = 'Data Inventory Physical Location'
    _rec_name = 'physical_location_id'

    data_inventory_id = fields.Many2one('data.inventory', required=True, ondelete='cascade', index=True)
    physical_location_id = fields.Many2one('physical.location', string='Physical Location',
                                           required=True, ondelete='cascade', index=True)
    description = fields.Text(string='Description')
    _unique_location = models.Constraint(
        'UNIQUE (data_inventory_id, physical_location_id)',
        'The physical location is already associated with this data asset.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        links = super().create(vals_list)
        if not self.env.context.get('skip_location_sync'):
            for link in links:
                link.data_inventory_id.with_context(skip_location_sync=True).write({
                    'physical_location_ids': [(4, link.physical_location_id.id)],
                })
        return links

    def write(self, vals):
        if not {'data_inventory_id', 'physical_location_id'} & vals.keys():
            return super().write(vals)
        old_pairs = [(link.data_inventory_id, link.physical_location_id) for link in self]
        result = super().write(vals)
        if not self.env.context.get('skip_location_sync'):
            for inventory, location in old_pairs:
                inventory.with_context(skip_location_sync=True).write({'physical_location_ids': [(3, location.id)]})
            for link in self:
                link.data_inventory_id.with_context(skip_location_sync=True).write({
                    'physical_location_ids': [(4, link.physical_location_id.id)],
                })
        return result

    def unlink(self):
        pairs = [(link.data_inventory_id, link.physical_location_id) for link in self]
        result = super().unlink()
        if not self.env.context.get('skip_location_sync'):
            for inventory, location in pairs:
                inventory.with_context(skip_location_sync=True).write({'physical_location_ids': [(3, location.id)]})
        return result

    def action_open_related_record(self):
        self.ensure_one()
        return _open_related_record(self.physical_location_id)

class DataInventoryItInventory(models.Model):
    _name = 'data.inventory.it.inventory'
    _rec_name = 'it_inventory_id'
    data_inventory_id = fields.Many2one('data.inventory', string='Data Inventory')
    it_inventory_id = fields.Many2one('it.inventory', string='IT Inventory')
    description = fields.Text(string='Description')

    def action_open_related_record(self):
        self.ensure_one()
        return _open_related_record(self.it_inventory_id)

class ItInventoryItComponent(models.Model):
    _name = 'it.inventory.it.component'
    _rec_name = 'it_component_id'
    it_inventory_id = fields.Many2one('it.inventory', string='IT Asset')
    it_component_id = fields.Many2one('it.components', string='IT Component')
    tcp_inventory_ids = fields.One2many('it_inventory.tcp_ports.grc', 'it_inventory_component_id', string="TCP Ports")
    ip = fields.Char(string=_('IP'))
    url = fields.Char(string=_('URL'))
    is_cloud = fields.Boolean(string=_('Cloud Hosted?'), required=True, default=False)
    description = fields.Text(string='Description')
    responsible = fields.Many2one('res.users', string="Responsible")
    color = fields.Integer(string="Color", default=lambda x: x.default_color())

    def default_color(self):
        return r.randrange(11)

    @api.constrains('color')
    def _check_color_nonnegative(self):
        for record in self:
            if record.color < 0:
                raise ValidationError(_("Color cannot be negative."))


class ItComponents(models.Model):
    _name ='it.components'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="IT Component", tracking=True, translate=True)
    description = fields.Text(string="Description", tracking=True, translate=True)
    active = fields.Boolean(default=True)

    _unique_name = models.Constraint(
        'UNIQUE (name)',
        'IT Component name already exist.!',
    )

class TCPPorts(models.Model):
    _name = 'tcp.ports'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="TCP Port", tracking=True, translate=True)
    description = fields.Text(string="Description", tracking=True, translate=True)
    active = fields.Boolean(default=True)

    _unique_name = models.Constraint(
        'UNIQUE (name)',
        'TCP Port name already exist.!',
    )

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

    @api.constrains('color')
    def _check_color_nonnegative(self):
        for record in self:
            if record.color < 0:
                raise ValidationError(_("Color cannot be negative."))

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

    signup_expiration = fields.Datetime(groups="base.group_erp_manager,base.group_system")
    signup_token = fields.Char(groups="base.group_erp_manager,base.group_system")
    signup_type = fields.Char(groups="base.group_erp_manager,base.group_system")