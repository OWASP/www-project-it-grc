# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import logging
import random

_logger = logging.getLogger(__name__)

def _attribute_color(_self):
    return random.randint(1, 11)


class ControlTypeColor(models.Model):
    _inherit = 'control.type'

    color = fields.Integer(default=_attribute_color)

    @api.constrains('color')
    def _check_color_nonnegative(self):
        if any(record.color < 0 for record in self):
            raise ValidationError(_("Color cannot be negative."))


class SecurityPropertyColor(models.Model):
    _inherit = 'security.property'

    color = fields.Integer(default=_attribute_color)

    @api.constrains('color')
    def _check_color_nonnegative(self):
        if any(record.color < 0 for record in self):
            raise ValidationError(_("Color cannot be negative."))


class CybersecurityConceptColor(models.Model):
    _inherit = 'cybersecurity.concept'

    color = fields.Integer(default=_attribute_color)

    @api.constrains('color')
    def _check_color_nonnegative(self):
        if any(record.color < 0 for record in self):
            raise ValidationError(_("Color cannot be negative."))


class OperationalCapabilityColor(models.Model):
    _inherit = 'operational.capability'

    color = fields.Integer(default=_attribute_color)

    @api.constrains('color')
    def _check_color_nonnegative(self):
        if any(record.color < 0 for record in self):
            raise ValidationError(_("Color cannot be negative."))


class SecurityDomainColor(models.Model):
    _inherit = 'security.domain'

    color = fields.Integer(default=_attribute_color)

    @api.constrains('color')
    def _check_color_nonnegative(self):
        if any(record.color < 0 for record in self):
            raise ValidationError(_("Color cannot be negative."))


class DataInventoryInh(models.Model):
    _inherit = 'data.inventory'

    owner = fields.Many2one('res.users', string="Asset Owner")

class ControlDesignIso(models.Model):
    _inherit = 'control.design'

    control_type_id = fields.Many2many('control.type', string='Control Type')
    security_property_id = fields.Many2many('security.property', string='Security Property')
    cybersecurity_concept_id = fields.Many2many('cybersecurity.concept', string='Cybersecurity Concept')
    operational_capability_id = fields.Many2many('operational.capability', string='Operational Capability')
    security_domain_id = fields.Many2many('security.domain', string='Security Domain')

    iso_control_id = fields.Many2many(
        'iso.control',
        'control_design_iso_control_assignment_rel',
        'control_design_id',
        'iso_control_id',
        string='ISO Controls',
        help="Related ISO 27001 controls",
    )
