# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import logging
from collections import Counter

_logger = logging.getLogger(__name__)

def _seed_catalog_category(model, xmlid, name, description):
    existing_xmlid = model.env.ref('grcbit_risk_management.' + xmlid, raise_if_not_found=False)
    existing_alias = model.env.ref('grcbit_risk_management.' + xmlid + '_name', raise_if_not_found=False)
    if existing_xmlid or existing_alias:
        return
    category = model.with_context(lang='en_US', active_test=False).search([('name', '=', name)], limit=1)
    if category:
        if category.description != description:
            xmlid += '_name'
    else:
        category = model.with_context(lang='en_US').create({'name': name, 'description': description})
    model.env['ir.model.data'].create({
        'module': 'grcbit_risk_management',
        'name': xmlid,
        'model': model._name,
        'res_id': category.id,
        'noupdate': True,
    })


class ImpactLevel(models.Model):
    _name = 'impact.level'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Impact Level'
    _order = 'value, id'

    name = fields.Char(string=_('Impact Level'), required=True, translate=True, help="Classification system that categorizes the potential impact of a security breach on the confidentiality, integrity, or availability of information.")
    description = fields.Text(string=_('Description'), required=True, translate=True, help="Classification system that categorizes the potential impact of a security breach on the confidentiality, integrity, or availability of information.")
    value = fields.Integer(string=_('Value'), required=True, help="Classification system that categorizes the potential impact of a security breach on the confidentiality, integrity, or availability of information.")
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The impact level name already exists."),
    )
    _source_name_uniq = models.UniqueIndex(
        "((name->>'en_US'))",
        "The impact level name already exists.",
    )
    _level_uniq = models.Constraint(
        'UNIQUE (value)',
        _("The impact level value already exists."),
    )

    @api.constrains('value')
    def _check_nonnegative_value(self):
        if any(record.value < 0 for record in self):
            raise ValidationError(_("Impact Level Value cannot be negative."))

class ProbabilityLevel(models.Model):
    _name = 'probability.level'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Probability Level'
    _order = 'value, id'

    name = fields.Char(string=_('Probability Level'), required=True, translate=True, help="Likelihood that a threat will be able to exploit a vulnerability in a given period of time.")
    description = fields.Text(string=_('Description'), required=True, translate=True, help="Likelihood that a threat will be able to exploit a vulnerability in a given period of time.")
    value = fields.Integer(string=_('Value'), required=True, help="Likelihood that a threat will be able to exploit a vulnerability in a given period of time.")
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The probability level name already exists."),
    )
    _source_name_uniq = models.UniqueIndex(
        "((name->>'en_US'))",
        "The probability level name already exists.",
    )
    _level_uniq = models.Constraint(
        'UNIQUE (value)',
        _("The probability level value already exists."),
    )

    @api.constrains('value')
    def _check_nonnegative_value(self):
        if any(record.value < 0 for record in self):
            raise ValidationError(_("Probability Level Value cannot be negative."))

class RiskLevel(models.Model):
    _name = 'risk.level'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Risk Level'
    _order = 'value, id'

    name = fields.Char(string=_('Risk Level'), required=True, translate=True, help="Measure of how much risk someone is willing to take on in order to achieve a certain reward.")
    description = fields.Text(string=_('Description'), required=True, translate=True, help="Measure of how much risk someone is willing to take on in order to achieve a certain reward.")
    value = fields.Integer(string=_('Value'), required=True, help="Measure of how much risk someone is willing to take on in order to achieve a certain reward.")
    min_score = fields.Integer(string=_('Minimum Score'))
    max_score = fields.Integer(string=_('Maximum Score'))
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The risk level name already exists."),
    )
    _source_name_uniq = models.UniqueIndex(
        "((name->>'en_US'))",
        "The risk level name already exists.",
    )
    _level_uniq = models.Constraint(
        'UNIQUE (value)',
        _("The risk level value already exists."),
    )

    @api.constrains('value', 'min_score', 'max_score')
    def _check_nonnegative_values(self):
        for record in self:
            if min(record.value, record.min_score, record.max_score) < 0:
                raise ValidationError(_("Risk Level Values and Scores cannot be negative."))

class InherentRiskLevel(models.Model):
    _name = 'inherent.risk.level'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Inherent Risk Level'
    _rec_name = 'risk_level_name'

    impact_level_id      = fields.Many2one('impact.level', string=_('Impact Level'), required=True, help="Classification system that categorizes the potential impact of a security breach on the confidentiality, integrity, or availability of information.")
    probability_level_id = fields.Many2one('probability.level', string=_('Probability Level'), required=True, help="Likelihood that a threat will be able to exploit a vulnerability in a given period of time.")
    risk_level_id        = fields.Many2one('risk.level', string=_('Risk Level'), required=True, help="Measure of how much risk someone is willing to take on in order to achieve a certain reward.")
    risk_level_name      = fields.Char(related='risk_level_id.name', string=_('Inherent Risk Level'), required=True)
    risk_level_value = fields.Integer(related='risk_level_id.value')
    score = fields.Integer(compute='_compute_score')
    description = fields.Text(string=_('Description'), required=True, translate=True)
    color = fields.Integer(string=_('Color'))
    active = fields.Boolean(default=True)

    @api.depends('impact_level_id.value', 'probability_level_id.value')
    def _compute_score(self):
        for record in self:
            record.score = record.impact_level_id.value * record.probability_level_id.value

    @api.constrains('color')
    def _check_color_nonnegative(self):
        if any(record.color < 0 for record in self):
            raise ValidationError(_("Color cannot be negative."))

class RiskClassification(models.Model):
    _name = 'risk.classification'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Risk Classification'

    name = fields.Char(string=_('Risk Category'), required=True, translate=True, help="Way to classify risks based on different activities an organization or business may perform.")
    description = fields.Text(string=_('Description'), required=True, translate=True, help="Way to classify risks based on different activities an organization or business may perform.")
    active = fields.Boolean(default=True)
    company_risk_count = fields.Integer(string=_("Company Risk Count"))
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The risk classification name already exists."),
    )
    _source_name_uniq = models.UniqueIndex(
        "((name->>'en_US'))",
        "The risk classification name already exists.",
    )

    @api.model
    def _seed_catalog_category(self, xmlid, name, description):
        _seed_catalog_category(self, xmlid, name, description)

    @api.constrains('company_risk_count')
    def _check_company_risk_count(self):
        if any(record.company_risk_count < 0 for record in self):
            raise ValidationError(_("Company Risk Count cannot be negative."))

    @api.model
    def web_read_group(self, domain, groupby, aggregates=(), limit=None, offset=0, order=None, **kwargs):
        res = super().web_read_group(domain, groupby, aggregates, limit=limit, offset=offset, order=order, **kwargs)
        for i in self.env['risk.classification'].search([]):
            _logger.info('grcbitdebug:' + str(i))
            company_risk = self.env['company.risk'].search([('risk_classification', 'in', [i.id] )])
            self.env['risk.classification'].sudo().search([('id','=',i.id)]).sudo().write({'company_risk_count':len(company_risk)})
        return res

class RiskFactor(models.Model):
    _name = 'risk.factor'
    _inherit = ["mail.thread", "mail.activity.mixin", "grcbit.review.approval.mixin", "grcbit.approver.access.mixin"]
    _description = 'Risk Factor'
    _order = 'risk_id'
    _rec_name = 'display_name'

    display_name = fields.Char(string=_('Control Category'), compute='_compute_display_name', required=True)
    name = fields.Text(string=_('Risk Factor'), required=True, help="Collective name for circumstances affecting the likelihood or impact of a security risk.")
    risk_id = fields.Char(string=_('Risk ID'), required=True, index=True, copy=False, default='New')
    data_inventory_id = fields.Many2many('data.inventory',string=_('Data Asset'), tracking=True)
    it_inventory_id = fields.Many2one('it.inventory',string=_('IT Inventory'), tracking=True)
    company_risk_ids = fields.Many2many('company.risk', string=_("Company Risk"), tracking=True)
    control_design_ids = fields.Many2many(
        'control.design', 'control_design_risk_factor_rel',
        'risk_factor_id', 'control_design_id', string='Controls', readonly=True,
    )
    consequence = fields.Text(string=_('Consequence'), required=True, help="Effect (change or non-change), usually associated with an event or condition or with the system and usually allowed, facilitated, caused, prevented, changed, or contributed to by the event, condition, or system.")
    threat_model = fields.Html(string='Threat Model')
    impact_level_id = fields.Many2one('impact.level', string=_('Impact Level'), required=True, tracking=True, help="Classification system that categorizes the potential impact of a security breach on the confidentiality, integrity, or availability of information.")
    probability_level_id = fields.Many2one('probability.level', string=_('Probability Level'), required=True, tracking=True, help="Likelihood that a threat will be able to exploit a vulnerability in a given period of time.")
    responsible = fields.Many2one('res.users', string=_('Risk Owner'), tracking=True)
    quantification = fields.Float(string=_('Quantification'), tracking=True, required=True, help="Process that measures and evaluates the potential impact of a risk on a business, often in terms of dollars.")
    inherent_risk = fields.Char(string=_('Inherent Risk'), compute='_compute_inherent_risk', store=True, tracking=True)
    residual_risk  = fields.Char(string=_('Residual Risk'), tracking=True)
    inherent_risk_display = fields.Char(string=_('Inherent Risk'), compute='_compute_risk_values')
    residual_risk_display = fields.Char(string=_('Residual Risk'), compute='_compute_risk_values')
    inherent_risk_value = fields.Integer(compute='_compute_risk_values')
    residual_risk_value = fields.Integer(compute='_compute_risk_values')
    attachment = fields.Many2many('ir.attachment', string=_("Attachment"))
    active = fields.Boolean(default=True)
    state = fields.Selection([
        ('draft', 'Draft'), ('review', 'In Review'),
        ('approved', 'Approved'), ('obsolete', 'Obsolete'),
    ], default='draft', required=True, tracking=True, index=True, copy=False)
    review_by_ids = fields.Many2many(
        'res.users', 'risk_factor_review_employee_rel', 'risk_id', 'employee_id',
        string='Review By', readonly=True, tracking=True, copy=False,
    )
    obsoleted_by_ids = fields.Many2many(
        'res.users', 'risk_factor_obsoleted_employee_rel', 'risk_id', 'employee_id',
        string='Obsoleted By', readonly=True, tracking=True, copy=False,
    )
    residual_risk_count = fields.Integer(string=_("Residual count"))
    risk_factor_company_risk_ids = fields.One2many('risk.factor.company.risk','risk_factor_id', string='Company Risk')

    @api.constrains('quantification')
    def _check_quantification_nonnegative(self):
        if any(record.quantification < 0 for record in self):
            raise ValidationError(_("Quantification cannot be negative."))

    @api.constrains('residual_risk_count')
    def _check_residual_risk_count(self):
        if any(record.residual_risk_count < 0 for record in self):
            raise ValidationError(_("Residual Risk Count cannot be negative."))

    @api.model
    def _get_view(self, view_id=None, view_type='form', **options):
        arch, view = super()._get_view(view_id=view_id, view_type=view_type, **options)
        if view_type in ('form', 'list'):
            if not arch.xpath(".//field[@name='state' and not(ancestor::field)]"):
                from lxml import etree
                arch.insert(0, etree.Element('field', name='state', **{
                    'invisible' if view_type == 'form' else 'column_invisible': '1',
                }))
            for field in arch.xpath(".//field[not(ancestor::field)]"):
                readonly = field.get('readonly')
                condition = "state in ('approved', 'obsolete')"
                field.set('readonly', f"({readonly}) or {condition}" if readonly else condition)
        return arch, view

    def action_submit_review(self):
        self.write({'state': 'review'})

    def action_approve(self):
        self.write({'state': 'approved'})

    def action_reset_draft(self):
        self.write({'state': 'draft', 'active': True})

    def action_obsolete(self):
        self.write({'state': 'obsolete', 'active': False})

    @api.depends('inherent_risk', 'residual_risk')
    @api.depends_context('lang')
    def _compute_risk_values(self):
        names = set(self.mapped('inherent_risk') + self.mapped('residual_risk')) - {False, ''}
        levels = self.env['risk.level'].with_context(active_test=False, lang='en_US').search([('name', 'in', list(names))])
        values = {level.name: level for level in levels}
        for risk in self:
            inherent = values.get(risk.inherent_risk)
            residual = values.get(risk.residual_risk)
            risk.inherent_risk_value = inherent.value if inherent else 0
            risk.residual_risk_value = residual.value if residual else 0
            risk.inherent_risk_display = inherent.with_context(lang=self.env.lang).name if inherent else risk.inherent_risk
            risk.residual_risk_display = residual.with_context(lang=self.env.lang).name if residual else risk.residual_risk

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = self._prepare_approval_create(vals_list)
        for vals in vals_list:
            vals['risk_id'] = self.env['ir.sequence'].next_by_code('risk.id.sequence')
        return super().create(vals_list)

    @api.depends('risk_id', 'name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = ' '.join(
                part for part in (record.risk_id, record.name) if part
            )

    def write(self, vals):
        vals = self._prepare_approval_write(vals)
        returning_to_draft = self.filtered(lambda risk: risk.state != 'draft') if vals.get('state') == 'draft' else self.browse()
        result = super().write(vals)
        if {'impact_level_id', 'probability_level_id'} & vals.keys():
            self._compute_inherent_risk()
            self.flush_recordset(['inherent_risk'])
            self._recompute_residual_risk()
        if returning_to_draft:
            self.env['control.design'].flush_model(['risk_factor_id'])
            self.env.cr.execute("""
                SELECT DISTINCT control_design_id FROM control_design_risk_factor_rel
                 WHERE risk_factor_id IN %s
            """, [tuple(returning_to_draft.ids)])
            controls = self.env['control.design'].with_context(active_test=False).browse(
                [row[0] for row in self.env.cr.fetchall()]
            )
            if controls:
                controls.check_access('write')
                controls.action_draft()
            returning_to_draft.write({'residual_risk': False})
        return result

    @api.depends('probability_level_id', 'impact_level_id')
    def _compute_inherent_risk(self):
        combinations = self.env['inherent.risk.level'].with_context(active_test=True).search([
            ('probability_level_id', 'in', self.mapped('probability_level_id').ids),
            ('impact_level_id', 'in', self.mapped('impact_level_id').ids),
        ])
        levels = {
            (row.probability_level_id.id, row.impact_level_id.id): row.risk_level_id.with_context(lang='en_US').name
            for row in combinations
        }
        for risk in self:
            risk.inherent_risk = levels.get((risk.probability_level_id.id, risk.impact_level_id.id), False)

    @api.onchange('probability_level_id', 'impact_level_id')
    def _onchange_risk_levels(self):
        for risk in self:
            risk.residual_risk = risk._get_residual_risk()

    def _get_residual_risk(self):
        self.ensure_one()
        if not self.id:
            return False

        combination = self.env['inherent.risk.level'].search([
            ('probability_level_id', '=', self.probability_level_id.id),
            ('impact_level_id', '=', self.impact_level_id.id),
        ], limit=1)
        if not combination:
            return False
        inherent_level = combination.risk_level_id

        controls = self.env['control.design'].search([
            ('risk_factor_id', 'in', self.ids),
            ('state', 'in', ('implemented', 'approved')),
            ('control_evaluation_criteria_id', '!=', False),
        ])
        controls = controls.filtered('control_evaluation_criteria_id')
        if not controls:
            return False

        counts = Counter(control.control_evaluation_criteria_id.level for control in controls)
        most_common = max(counts.values())
        # On ties, use the lower effectiveness rating to avoid understating risk.
        selected_level = min(level for level, count in counts.items() if count == most_common)
        evaluation = controls.filtered(
            lambda control: control.control_evaluation_criteria_id.level == selected_level
        ).mapped('control_evaluation_criteria_id')[:1]
        residual = self.env['residual.risk.level'].search([
            ('inherent_risk_level_id', '=', inherent_level.id),
            ('control_evaluation_criteria_id', '=', evaluation.id),
            ('active', '=', True),
        ], limit=1)
        return residual.residual_risk_level_id.with_context(lang='en_US').name or False

    def _recompute_residual_risk(self):
        for risk in self:
            risk.residual_risk = risk._get_residual_risk()

    @api.model
    def web_read_group(self, domain, groupby, aggregates=(), limit=None, offset=0, order=None, **kwargs):
        res = super().web_read_group(domain, groupby, aggregates, limit=limit, offset=offset, order=order, **kwargs)
        
        valdos = []
        for i in self.env['risk.factor'].search([]):
            if i.residual_risk:
                valdos.append(i.residual_risk)
            self.env['risk.factor'].sudo().search([('id','=',i.id)]).sudo().write({
                'residual_risk_count':(len(valdos))
            })
        return res

class RiskFactorCompanyRisk(models.Model):
    _name = 'risk.factor.company.risk'
    _rec_name = 'risk_factor_id'
    risk_factor_id = fields.Many2one('risk.factor', string='Risk Factor')
    company_risk_id= fields.Many2one('company.risk', string='Company Risk')
    description = fields.Text(string='Description')
    risk_level = fields.Many2one(related='company_risk_id.risk_level', string='Risk Level')

    def action_open_details(self):
        self.ensure_one()
        if not self.company_risk_id:
            raise ValidationError(self.env._('Select a strategic risk to view its details.'))
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._('Strategic Risk'),
            'res_model': 'company.risk',
            'res_id': self.company_risk_id.id,
            'views': [(self.env.ref('grcbit_risk_management.company_risk_form').id, 'form')],
            'target': 'current',
        }

class ResidualRiskLevel(models.Model):
    _name = 'residual.risk.level'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Residual Risk Level'

    inherent_risk_level_id = fields.Many2one('risk.level', string=_('Inherent Risk'), required=True, help="Level of risk an entity faces before taking actions to change its likelihood or impact.")
    control_evaluation_criteria_id = fields.Many2one('control.evaluation.criteria', string=_('Control Implementation Criteria'), required=True)
    residual_risk_level_id = fields.Many2one('risk.level', string=_('Residual Risk'), required=True, help="Amount of risk that remains after actions have been taken to reduce or eliminate it.")
    residual_risk_level_name = fields.Char(related='residual_risk_level_id.name', string=_('Residual Risk Level'), required=True)
    residual_risk_level_value = fields.Integer(related='residual_risk_level_id.value')
    active = fields.Boolean(default=True)
