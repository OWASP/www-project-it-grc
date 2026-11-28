# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.tools.convert import convert_file
import logging

_logger = logging.getLogger(__name__)

#--------------------------
# ISO 27001:2022 - Controls
#--------------------------

class ControlCategory(models.Model):
    _name = 'control.category'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Control Category'
    _rec_name = 'name'
    _rec_names_search = ['id_control_category', 'name']

    display_name = fields.Char(string=_('Control Category'), compute='_compute_display_name')
    id_control_category = fields.Char(string=_('ID Control Category'), required=True)
    name = fields.Char(string=_('Control Category'), required=True, translate=True)
    description = fields.Html(string=_('Description'), translate=True)
    statement_applicability_count = fields.Integer(string=_('Statement Applicability Acount'))
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The control category name already exists."),
    )
    _id_control_category_uniq = models.Constraint(
        'UNIQUE (id_control_category)',
        _("The control category ID already exists."),
    )

    @api.constrains('statement_applicability_count')
    def _check_statement_applicability_count(self):
        if any(record.statement_applicability_count < 0 for record in self):
            raise ValidationError(_("Statement Applicability Count cannot be negative."))

    @api.model
    def _seed_iso_category(self, xmlid, code, name, description):
        prefix = 'grcbit_iso27001.'
        if self.env.ref(prefix + xmlid, raise_if_not_found=False) or self.env.ref(
            prefix + xmlid + '_existing', raise_if_not_found=False
        ):
            return
        categories = self.with_context(lang='en_US', active_test=False)
        category = categories.search([('id_control_category', '=', code)], limit=1)
        if not category:
            if categories.search([('name', '=', name)], limit=1):
                raise ValidationError(_(
                    "The control category %(name)s already exists with a different ID.",
                    name=name,
                ))
            category = categories.create({
                'id_control_category': code,
                'name': name,
                'description': description,
            })
        elif category.name != name:
            # Do not apply the default name translation to a customized category.
            xmlid += '_existing'
        self.env['ir.model.data'].create({
            'module': 'grcbit_iso27001',
            'name': xmlid,
            'model': self._name,
            'res_id': category.id,
            'noupdate': True,
        })

    @api.depends('id_control_category','name')
    @api.depends_context('lang')
    def _compute_display_name(self):
        for i in self:
            i.display_name = ' '.join(part for part in (i.id_control_category, i.name) if part)

    @api.model
    def web_read_group(self, domain, groupby, aggregates=(), limit=None, offset=0, order=None, **kwargs):
        res = super().web_read_group(domain, groupby, aggregates, limit=limit, offset=offset, order=order, **kwargs)
        for i in self.env['control.category'].search([]):
            data_assets = self.env['statement.applicability'].search([('name.control_category_id', '=', i.id )])
            self.env['control.category'].sudo().search([('id','=',i.id)]).sudo().write({'statement_applicability_count':len(data_assets)})
        return res

class IsoControl(models.Model):
    _name = 'iso.control'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'ISO Control'
    _order = 'id ASC'

    _rec_name = 'name'
    _rec_names_search = ['id_iso_control', 'name']
    id_iso_control = fields.Char(string=_('ID ISO Control'), required=True, readonly=True, copy=False)
    name = fields.Char(string=_('Control Title'), required=True, translate=True)
    display_name = fields.Char(string=_('Control Title'), compute='_compute_display_name')
    control_category_id = fields.Many2one('control.category', string=_('Control Category'), required=True)
    control_type_id = fields.Many2many('control.type', string=_('Control Type'), required=True)
    security_property_id = fields.Many2many('security.property', string=_('Security Property'), required=True)
    cybersecurity_concept_id = fields.Many2many('cybersecurity.concept', string=_('Cybersecurity Concept'), required=True)
    operational_capability_id = fields.Many2many('operational.capability', string=_('Operational Capability'), required=True)
    security_domain_id = fields.Many2many('security.domain', string=_('Security Domain'), required=True)
    control = fields.Html(string=_('Control'), required=True, translate=True)
    purpose = fields.Html(string=_('Purpose'), required=True, translate=True)
    guidance = fields.Html(string=_('Guidance'), required=True, translate=True)
    other_information = fields.Html(string=_('Other Information'), translate=True)
    attachment = fields.Many2many('ir.attachment', string=_("Attachment"))
    active = fields.Boolean(default=True)
    control_design_ids = fields.Many2many(
        'control.design', 'control_design_iso_control_assignment_rel',
        'iso_control_id', 'control_design_id', string='Control Designs',
    )
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The ISO control name already exists."),
    )
    _id_iso_control_uniq = models.Constraint(
        'UNIQUE (id_iso_control)',
        _("The ISO control ID already exists."),
    )

    @api.model_create_multi
    def create(self, vals_list):
        controls = self.sudo().with_context(active_test=False)
        for vals in vals_list:
            while True:
                code = self.env['ir.sequence'].next_by_code('iso.control.sequence')
                if not code:
                    raise ValidationError(_("The ISO control sequence is not configured."))
                if not controls.search_count([('id_iso_control', '=', code)]):
                    break
            vals['id_iso_control'] = code
        return super().create(vals_list)

    @api.model
    def _install_control_catalog(self):
        convert_file(self.env, 'grcbit_iso27001', 'data/iso.control.csv', {}, mode='init', noupdate=True)

    @api.depends('id_iso_control','name')
    @api.depends_context('lang')
    def _compute_display_name(self):
        for i in self:
            i.display_name = ' '.join(part for part in (i.id_iso_control, i.name) if part)

    def _get_covering_designs(self):
        self.ensure_one()
        return self.with_context(active_test=False).control_design_ids.filtered(
            lambda design: design.active and design.state != 'obsolete'
        )

    def action_view_details(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("ISO Control"),
            'res_model': self._name,
            'res_id': self.id,
            'views': [(self.env.ref('grcbit_iso27001.iso_control_form').id, 'form')],
            'target': 'new',
        }

class StatementApplicability(models.Model):
    _name = 'statement.applicability'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Statement Applicability'
    _order = 'name'

    name = fields.Many2one('iso.control', string=_('ISO Control'), required=True)
    is_applicable = fields.Boolean(string=_('Is Applicable?'), required=True)
    reason_selection = fields.Text(string=_('Reason for Selection'), required=True, help="Reason for including or excluding any of the SoA controls in the ISMS.")
    control_status = fields.Float(string='Control Status', compute='_compute_control_metrics', store=True, aggregator='avg', help="Average implementation status of covering control designs.")
    control_coverage_percentage = fields.Float(string='Control Coverage', compute='_compute_control_metrics', store=True, aggregator='avg', help="100% when an applicable ISO control has a covering control design, otherwise 0%.")
    iso_control_design = fields.Float(string='ISO Control Design', compute='_compute_control_metrics', store=True, aggregator='avg', help="Average design criterion of covering control designs, with levels 1-5 mapped to 20-100%.")
    iso_control_effectiveness = fields.Float(string='ISO Control Effectiveness', compute='_compute_control_metrics', store=True, aggregator='avg', help="Average effectiveness criterion of covering control designs, with levels 1-5 mapped to 20-100%.")
    control_category_id = fields.Many2one('control.category', string=_("Control Category"), related="name.control_category_id", store=True)

    attachment = fields.Many2many('ir.attachment', string=_("Attachment"))
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The control name already exists."),
    )

    @api.depends(
        'name', 'is_applicable', 'name.control_design_ids',
        'name.control_design_ids.active', 'name.control_design_ids.state',
        'name.control_design_ids.control_design_criteria_id.level',
        'name.control_design_ids.control_evaluation_criteria_id.level',
    )
    def _compute_control_metrics(self):
        state_scores = {'design': 25, 'in_progress': 50, 'implemented': 75, 'approved': 100}
        for statement in self:
            designs = statement.name._get_covering_designs() if statement.is_applicable and statement.name else self.env['control.design']
            count = len(designs)
            statement.control_coverage_percentage = 100 if count else 0
            statement.control_status = sum(state_scores.get(design.state, 0) for design in designs) / count if count else 0
            statement.iso_control_design = sum(
                min(100, max(0, design.control_design_criteria_id.level * 20))
                for design in designs
            ) / count if count else 0
            statement.iso_control_effectiveness = sum(
                min(100, max(0, design.control_evaluation_criteria_id.level * 20))
                for design in designs
            ) / count if count else 0

    def get_iso_contol(self, category_id):
        iso_control = self.env['iso.control'].search([])
        data = []
        for cat in iso_control.filtered(lambda x: x.control_category_id.id_control_category == str(category_id)):
            data.append(cat.id)
        return len(data)
    
    def get_is_applicable(self, category_id):
        statement_applicability = self.env['statement.applicability'].search([('is_applicable','=',True)])
        data = []
        for cat in statement_applicability.filtered(lambda x: x.name.control_category_id.id_control_category == str(category_id)):
            data.append(cat.id)
        return len(data)
    
    def get_is_status_avg(self, category_id):
        statement_applicability = self.env['statement.applicability'].search([('is_applicable', '=', True)])
        data = []
        percentage = 0
        total = 0
        for cat in statement_applicability.filtered(lambda x: x.name.control_category_id.id_control_category == str(category_id)):
            data.append(cat.id)
            percentage += cat.control_status
        if len(data) > 0:
            total = percentage / len(data)
        else:
            total = 0
        return int(total)

class IsmsPeople(models.Model):
    _name = 'isms.people'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = 'isms_people_name'

    isms_people_name = fields.Char(string=_("People Name"))
    state = fields.Selection([
        ('draft','Draft'),
        ('approve','Approve')
    ], string="Status", default="draft")
    isms_people_description = fields.Html(string=_("ISMS Responsibilities"))
    isms_people_job_position = fields.Char(string=_("Job Position"))
    isms_people_email = fields.Char(string=_("Email"))

    def action_approve(self):
        for rec in self:
            rec.state = 'approve'
    
    def action_draft(self):
        for rec in self:
            rec.state = 'draft'
