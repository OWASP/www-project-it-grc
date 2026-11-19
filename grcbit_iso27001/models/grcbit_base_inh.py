# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
import logging
from datetime import date
from statistics import mode

_logger = logging.getLogger(__name__)

class ResPartnerIsoInh(models.Model):
    _inherit = 'hr.employee'

    isms_roles_ids = fields.Many2many('isms.role', string=_("ISMS Role"))

class ItInventoryInh(models.Model):
    _inherit = 'it.inventory'

    responsible = fields.Many2one('hr.employee', string="IT Admin")

class DataInventoryInh(models.Model):
    _inherit = 'data.inventory'

    owner = fields.Many2one('hr.employee', string="Asset Owner")

class ControlDesignIso(models.Model):
    _inherit = 'control.design'

    control_type_id = fields.Many2many('control.type', string='Control Type', required=True)
    security_property_id = fields.Many2many('security.property', string='Security Property', required=True)
    cybersecurity_concept_id = fields.Many2many('cybersecurity.concept', string='Cybersecurity Concept', required=True)
    operational_capability_id = fields.Many2many('operational.capability', string='Operational Capability', required=True)
    security_domain_id = fields.Many2many('security.domain', string='Security Domain', required=True)

    iso_control_id = fields.Many2many(
        'iso.control',
        string='ISO Control',
        help="Related ISO 27001 controls",
    )
