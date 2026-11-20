# -*- coding: utf-8 -*-
import logging
from datetime import date
from statistics import mode
from odoo import models, fields, api, _

_logger = logging.getLogger(__name__)

class ControlDesign(models.Model):
    _inherit = 'control.design'

    compliance_control_ids = fields.Many2many(
        'compliance.control',
        string='Compliance Requirements',
    )
    applicable_compliance_control_ids = fields.Many2many(
        'compliance.control',
        string='Compliance Requirements',
        compute='_compute_applicable_compliance_controls',
        inverse='_inverse_applicable_compliance_controls',
    )

    @api.depends(
        'compliance_control_ids',
        'compliance_control_ids.compliance_control_objective_id.compliance_version_id.is_applicable',
    )
    def _compute_applicable_compliance_controls(self):
        for control in self:
            control.applicable_compliance_control_ids = control.compliance_control_ids.filtered(
                lambda requirement: requirement.compliance_control_objective_id.compliance_version_id.is_applicable
            )

    def _inverse_applicable_compliance_controls(self):
        for control in self:
            hidden = control.compliance_control_ids.filtered(
                lambda requirement: not requirement.compliance_control_objective_id.compliance_version_id.is_applicable
            )
            control.compliance_control_ids = hidden | control.applicable_compliance_control_ids


class ComplianceVersion(models.Model):
    _name = 'compliance.version'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Compliance Version'

    name = fields.Char(string='Compliance Version', required=True, translate=True)
    active = fields.Boolean(default=True)
    is_applicable = fields.Boolean(string="Is Applicable")
    description  = fields.Text(string='Description', translate=True)
    compliance_control_objective_ids = fields.One2many('compliance.control.objective', 'compliance_version_id', string=' ', required=True  )
    attachment_file = fields.Binary(string="Attachment")
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        "The compliance version name already exists.",
    )
    _source_name_uniq = models.UniqueIndex(
        "((name->>'en_US'))",
        "The compliance version name already exists.",
    )


    def get_data_records(self):
        records = []
        controls = self.env['control.design']
        for version in self:
            for objective in version.compliance_control_objective_ids:
                for requirement in objective.compliance_control_ids:
                    designs = controls.search([
                        ('compliance_control_ids', 'in', requirement.id),
                    ])
                    records.append([
                        requirement.display_name,
                        requirement.description or '',
                        ', '.join(designs.mapped('display_name')),
                    ])
        return records

class ComplianceControlObjective(models.Model):
    _name = 'compliance.control.objective'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Compliance Objective'

    name = fields.Char(string='Compliance Objective', required=True, translate=True)
    active = fields.Boolean(default=True)
    compliance_version_id = fields.Many2one('compliance.version', string='Compliance Version')
    description  = fields.Html(string='Description', translate=True)
    compliance_control_ids = fields.One2many('compliance.control','compliance_control_objective_id', string=' ')
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        "The compliance objective name already exists.",
    )
    _source_name_uniq = models.UniqueIndex(
        "((name->>'en_US'))",
        "The compliance objective name already exists.",
    )

    @api.depends('compliance_version_id.name', 'name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = '%s - %s' % (rec.compliance_version_id.name or '', rec.name or '')

class ComplianceControl(models.Model):
    _name = 'compliance.control'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Compliance Requirement'

    name = fields.Char(string='Compliance Requirement', required=True, translate=True)
    active = fields.Boolean(default=True)
    compliance_control_objective_id = fields.Many2one('compliance.control.objective', string='Compliance Objective', required=True)
    description  = fields.Html(string='Description', translate=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        "The compliance requirement name already exists.",
    )
    _source_name_uniq = models.UniqueIndex(
        "((name->>'en_US'))",
        "The compliance requirement name already exists.",
    )

    @api.depends(
        'compliance_control_objective_id.compliance_version_id.name',
        'compliance_control_objective_id.name',
        'name',
    )
    def _compute_display_name(self):
        for rec in self:
            objective = rec.compliance_control_objective_id
            version = objective.compliance_version_id.name or ''
            rec.display_name = '%s - %s - %s' % (version, objective.name or '', rec.name or '')
