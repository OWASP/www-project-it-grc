from odoo import models


# Initialize these existing models before importing the ISO catalog translations.
class ControlType(models.Model):
    _inherit = 'control.type'


class CybersecurityConcept(models.Model):
    _inherit = 'cybersecurity.concept'


class SecurityProperty(models.Model):
    _inherit = 'security.property'


class OperationalCapability(models.Model):
    _inherit = 'operational.capability'


class SecurityDomain(models.Model):
    _inherit = 'security.domain'
