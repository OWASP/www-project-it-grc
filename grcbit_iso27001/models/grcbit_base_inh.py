# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
import logging
import random
from datetime import date
from statistics import mode

_logger = logging.getLogger(__name__)

def _attribute_color(_self):
    return random.randint(1, 11)


class ControlTypeColor(models.Model):
    _inherit = 'control.type'

    color = fields.Integer(default=_attribute_color)


class SecurityPropertyColor(models.Model):
    _inherit = 'security.property'

    color = fields.Integer(default=_attribute_color)


class CybersecurityConceptColor(models.Model):
    _inherit = 'cybersecurity.concept'

    color = fields.Integer(default=_attribute_color)


class OperationalCapabilityColor(models.Model):
    _inherit = 'operational.capability'

    color = fields.Integer(default=_attribute_color)


class SecurityDomainColor(models.Model):
    _inherit = 'security.domain'

    color = fields.Integer(default=_attribute_color)


class ItInventoryInh(models.Model):
    _inherit = 'it.inventory'

    responsible = fields.Many2one('hr.employee', string="IT Admin")

class DataInventoryInh(models.Model):
    _inherit = 'data.inventory'

    owner = fields.Many2one('hr.employee', string="Asset Owner")

class ControlDesignIso(models.Model):
    _inherit = 'control.design'

    control_type_id = fields.Many2many('control.type', string='Control Type')
    security_property_id = fields.Many2many('security.property', string='Security Property')
    cybersecurity_concept_id = fields.Many2many('cybersecurity.concept', string='Cybersecurity Concept')
    operational_capability_id = fields.Many2many('operational.capability', string='Operational Capability')
    security_domain_id = fields.Many2many('security.domain', string='Security Domain')

    iso_control_id = fields.Many2many(
        'control.category',
        'control_design_control_category_rel',
        'control_design_id',
        'control_category_id',
        string='Control Category',
        help="Related ISO 27001 control categories",
    )
