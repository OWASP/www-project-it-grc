# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import date


class ControlType(models.Model):
    _name = 'control.type'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Inventory'
    name = fields.Char(string='Control Type', required=True, translate=True, help="Attribute to view controls from the perspective of when and how the control modifies the risk with regard to the occurrence of an information security event.")
    description = fields.Text(string='Description', required=True, translate=True, help="Control type is an attribute to view controls from the perspective of when and how the control modifies the risk with regard to the occurrence of an information security event.")
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        "The control type name already exists.",
    )

class SecurityProperty(models.Model):
    _name = 'security.property'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Inventory'
    name = fields.Char(string='Security Property', required=True, translate=True, help="Information security properties is an attribute to view controls from the perspective of which characteristic of information the control safeguards.")
    description = fields.Text(string='Description', required=True, translate=True, help="Information security properties is an attribute to view controls from the perspective of which characteristic of information the control safeguards.")
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        "The security property name already exists.",
    )

class CybersecurityConcept(models.Model):
    _name = 'cybersecurity.concept'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Inventory'

    name = fields.Char(string='Cybersecurity Concept', required=True, translate=True, help=" Cybersecurity concepts is an attribute to view controls from the perspective of the association of controls to cybersecurity concepts.")
    description = fields.Text(string='Description', required=True, translate=True, help=" Cybersecurity concepts is an attribute to view controls from the perspective of the association of controls to cybersecurity concepts.")
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        "The cybersecurty concept name already exists.",
    )

class ControlDesignCriteria(models.Model):
    _name = 'control.design.criteria'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Design Criteria'
    _order = 'level, id'

    level = fields.Integer(string='Level', required=True, default=1)
    name = fields.Char(string='Name', required=True, translate=True, help="Measure that maintains and/or modifies risk. Controls include, but are not limited to, any process, policy, device, practice or other conditions.")
    description = fields.Text(string='Description', required=True, translate=True, help="Measure that maintains and/or modifies risk. Controls include, but are not limited to, any process, policy, device, practice or other conditions.")
    active = fields.Boolean(default=True)
    _level_uniq = models.Constraint('UNIQUE (level)', 'The design criterion level already exists.')

class ControlEvaluationCriteria(models.Model):
    _name = 'control.evaluation.criteria'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Implementation Criteria'
    _order = 'level, id'

    level = fields.Integer(string='Level', required=True, default=1)
    name = fields.Char(string='Name', required=True, translate=True, help="Measure that maintains and/or modifies risk. Controls include, but are not limited to, any process, policy, device, practice or other conditions.")
    description = fields.Text(string='Description', required=True, translate=True, help="Measure that maintains and/or modifies risk. Controls include, but are not limited to, any process, policy, device, practice or other conditions.")
    active = fields.Boolean(default=True)
    _level_uniq = models.Constraint('UNIQUE (level)', 'The effectiveness criterion level already exists.')

class ControlLine(models.Model):
    _name = 'control.line'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Control Line'

    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    attachment = fields.Many2many('ir.attachment', string="Attachment")
    is_implemented = fields.Boolean(string="Is Implemented?")
    control_design_id = fields.Many2one('control.design')
    active = fields.Boolean(default=True)
    control_periodicity = fields.Selection([
        ('1m','1 month'),
        ('2m','2 months'),
        ('3m','3 months'),
        ('4m','4 months'),
        ('5m','5 months'),
        ('6m','6 months'),
        ('7m','7 months'),
        ('8m','8 months'),
        ('9m','9 months'),
        ('10m','10 months'),
        ('11m','11 months'),
        ('1y','1 year'),
        ('pe','Per event'),
        ], required=True)
    
class ControlEvidence(models.Model):
    _name = 'control.evidence'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Control Evidence'
    
    name = fields.Char(string='Name', required=True)
    attachment = fields.Many2many('ir.attachment', string="Attachment")
    comment = fields.Text(string='Comment/Description')
    control_design_id = fields.Many2one('control.design')
    #responsible_id = fields.Many2one('hr.employee', string='Responsible', required=True, tracking=True)
    active = fields.Boolean(default=True)

    def action_view_details(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Control Evidence"),
            'res_model': self._name,
            'res_id': self.id,
            'views': [(self.env.ref('grcbit_risk_management.control_evidence_details_form').id, 'form')],
            'target': 'new',
        }

class SecurityDomain(models.Model):
    _name = 'security.domain'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Inventory'
    name = fields.Char(string='Security Domain', required=True, translate=True, help="Security domains is an attribute to view controls from the perspective of four information security domains: Governance and Ecosystem, Asset Management, Threat and Vulnerability Management, and Protective Processes.")
    description = fields.Text(string='Description', required=True, translate=True, help="Security domains is an attribute to view controls from the perspective of four information security domains: Governance and Ecosystem, Asset Management, Threat and Vulnerability Management, and Protective Processes.")
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        "The security domain name already exists.",
    )

class OperationalCapability(models.Model):
    _name = 'operational.capability'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Inventory'

    name = fields.Char(string=_('Operational Capability'), required=True, translate=True, help="Operational capabilities is an attribute to view controls from the practitioner's perspective of information security operational aspects and capabilities.")
    description = fields.Text(string=_('Description'), required=True, translate=True, help="Operational capabilities is an attribute to view controls from the practitioner's perspective of information security operational aspects and capabilities.")
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The operational capability name already exists."),
    )

class ActivityControl(models.Model):
    _name = 'activity.control'

    name = fields.Char(string="Activity")
    description = fields.Text(string="Description")
    control_design_id = fields.Many2one('control.design', string="Control")
    responsible_id = fields.Many2one('hr.employee', string='Responsible', required=True)
    policy = fields.Char(string="Policy")
    policy_upload = fields.Binary(string="Policy Document", attachment=True)

    def action_view_details(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Control Activity"),
            'res_model': self._name,
            'res_id': self.id,
            'views': [(self.env.ref('grcbit_risk_management.control_activity_details_form').id, 'form')],
            'target': 'new',
        }
    #iso_control_id = fields.Many2many('iso.control', string='ISO Control', help="Related ISO 27001 controls")

class ControlDesing(models.Model):
    _name = 'control.design'
    _inherit = ["mail.thread", "mail.activity.mixin", "grcbit.review.approval.mixin"]

    _description = 'Control Design'
    _order = 'control_id'
    _rec_name = 'display_name'

    state = fields.Selection([
        ('design','Design'),                           #25 %
        ('in_progress','In Progress'),                 #50 %
        ('implemented','Implemented'),                 #75 %
        ('approved','Approved'),                       #100%
        ('obsolete','Obsolete')],
        string='Status', 
        default='design',
        readonly=True, 
        copy=False,
        tracking=True,
    )
    control_id = fields.Char(
        string='Control ID', 
        required=True, 
        index=True, 
        copy=False, 
        default='New'
    )
    risk_factor_id = fields.Many2many(
        'risk.factor',
        string='Risk Factor',
        tracking=True,
        domain=[('state', '=', 'approved')],
        help="Collective name for circumstances affecting the likelihood or impact of a security risk.",
    )
    display_name = fields.Char(string='Control', compute='_compute_display_name')
    name = fields.Char(string='Control Title', required=True, help="Short name of the control")
    control_line_ids = fields.One2many('control.line', 'control_design_id', string='Control Guide')
    estimated_date = fields.Date(string='Estimated Implementation Date', help="Implementation control estimated date.")
    next_review_date = fields.Date(copy=False)
    description = fields.Text(string='Purpose', required=True, help="What the control is. Why the control should be implemented. How the control should be implemented.")
    control = fields.Text(string="Control", help="What the control is")
    evidence_guide = fields.Text(string='Evidence Guide')
    responsible_id = fields.Many2one('hr.employee', string='Responsible', required=True, tracking=True)
    is_key_control = fields.Boolean(string='Key Control', tracking=True)
    comment = fields.Text(string='Comment')
    evidence_pending = fields.Text(string='Evidence Pending')
    active = fields.Boolean(default=True)
    activity_control_ids = fields.One2many('activity.control', 'control_design_id', string="Activity Control", help="Actions established through policies and procedures that help ensure that management objectives are achieved.")
    control_evidence_ids = fields.One2many('control.evidence', 'control_design_id')
    control_evaluation_criteria_id = fields.Many2one('control.evaluation.criteria', string='Effectiveness Evaluation')
    control_design_criteria_id = fields.Many2one('control.design.criteria', string='Design Evaluation')
    design_date = fields.Date(string='Design Date', readonly=True)
    implementation_date = fields.Date(string='Implementation Date', readonly=True)
    approve_date  = fields.Date(string='Approve Date', readonly=True)
    rejected_date = fields.Date(string='Rejected Date', readonly=True)
    review_by_ids = fields.Many2many(
        'hr.employee', 'control_design_review_employee_rel', 'control_id', 'employee_id',
        string='Review By', readonly=True, tracking=True, copy=False,
    )
    obsoleted_by_ids = fields.Many2many(
        'hr.employee', 'control_design_obsoleted_employee_rel', 'control_id', 'employee_id',
        string='Obsoleted By', readonly=True, tracking=True, copy=False,
    )
    can_write = fields.Boolean(string="Puede editar Approval", compute="edit_now")
    draft_control = fields.Boolean(string="Puede editar Draft", compute="edit_now")

    draft_comment = fields.Text(string="Draft Comment")
    design_comment = fields.Text(string="Design Comment")
    implemented_comment = fields.Text(string="Implemented Comment")
    approved_comment = fields.Text(string="Approved Comment")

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
                name = field.get('name')
                if name == 'state':
                    continue
                if name in ('estimated_date', 'control_evidence_ids'):
                    condition = "state != 'in_progress'"
                elif name in ('control_evaluation_criteria_id', 'next_review_date'):
                    condition = "state != 'implemented'"
                else:
                    condition = "state != 'design'"
                readonly = field.get('readonly')
                field.set('readonly', f"({readonly}) or {condition}" if readonly else condition)
        return arch, view

    @api.depends('state')
    @api.depends_context('uid')
    def edit_now(self):
        manager = (
            self.env.user.has_group('grcbit_base.group_grc_admin')
            or self.env.user.has_group('grcbit_base.group_grc_consultant')
        )
        for rec in self:
            is_approval = self.env.user.has_group('grcbit_risk_management.group_control_approval')
            if (manager or is_approval) and rec.state == 'implemented':
                rec.can_write = True
            else:
                rec.can_write = False
            is_draft = self.env.user.has_group('grcbit_risk_management.group_control_draft')
            if (manager or is_draft) and rec.state == 'design':
                rec.draft_control = True
            else:
                rec.draft_control = False


    @api.model_create_multi
    def create(self, vals_list):
        defaults = self.default_get(['state', 'control_design_criteria_id', 'control_evaluation_criteria_id', 'next_review_date'])
        for vals in vals_list:
            state = vals.get('state', defaults.get('state', 'design'))
            if state != 'implemented' and vals.get('next_review_date', defaults.get('next_review_date')):
                raise UserError(self.env._("The next review date can only be changed during review."))
            if state == 'in_progress' and not vals.get('control_design_criteria_id', defaults.get('control_design_criteria_id')):
                raise ValidationError(self.env._("Design evaluation is required to start implementation."))
            if state == 'approved' and not vals.get('control_evaluation_criteria_id', defaults.get('control_evaluation_criteria_id')):
                raise ValidationError(self.env._("Effectiveness evaluation is required for approval."))
            vals['control_id'] = self.env['ir.sequence'].next_by_code('control.id.sequence')
        controls = super().create(vals_list)
        controls.mapped('risk_factor_id')._recompute_residual_risk()
        return controls

    @api.depends('control_id','name')
    def _compute_display_name(self):
        for i in self:
            i.display_name = i.control_id 

    def _transition_values(self, state):
        values = super()._transition_values(state)
        if state == 'approved':
            values['approve_date'] = values['approved_date']
        elif state == 'design' and self:
            values['approve_date'] = False
            values['control_design_criteria_id'] = False
            values['control_evaluation_criteria_id'] = False
        return values

    def action_draft(self):
        self.write({'state': 'design', 'active': True})
        self.design_date = ''
        self.implementation_date = ''
        self._status_control(self.id)

    def action_design(self):
        self.state = 'in_progress'
        self.design_date = date.today()
        self._status_control(self.id)

    def action_implemented(self):
        self.sudo().state = 'implemented'
        self.sudo().implementation_date = fields.Date.context_today(self)
        self.sudo()._status_control(self.id)

    def action_approved(self):
        self.state = 'approved'
        self._status_control(self.id)

    def action_rejected(self):
        self.state = 'in_progress'
        self.rejected_date = date.today()
        self._status_control(self.id)

    def action_obsolete(self):
        self.write({'state': 'obsolete', 'active': False})
        for control in self:
            control._status_control(control.id)

    def write(self, vals):
        if 'next_review_date' in vals and any(record.state != 'implemented' for record in self):
            raise UserError(self.env._("The next review date can only be changed during review."))
        state = vals.get('state')
        if state == 'in_progress':
            for record in self.filtered(lambda item: item.state == 'design'):
                if not vals.get('control_design_criteria_id', record.control_design_criteria_id.id):
                    raise ValidationError(self.env._("Design evaluation is required to start implementation."))
        if state == 'approved':
            for record in self.filtered(lambda item: item.state != 'approved'):
                if not vals.get('control_evaluation_criteria_id', record.control_evaluation_criteria_id.id):
                    raise ValidationError(self.env._("Effectiveness evaluation is required for approval."))
        risk_factors = self.mapped('risk_factor_id')
        result = super().write(vals)
        if {'active', 'state', 'control_evaluation_criteria_id', 'risk_factor_id'} & vals.keys():
            (risk_factors | self.mapped('risk_factor_id'))._recompute_residual_risk()
        return result

    def unlink(self):
        risk_factors = self.mapped('risk_factor_id')
        result = super().unlink()
        risk_factors._recompute_residual_risk()
        return result

    def _status_control(self, statement):
        if 'statement.applicability' not in self.env:
            return
        statement_record = self.env['statement.applicability'].search([('control_design_id','=',statement)]) 
        for s in statement_record:
            status = 0
            for i in s.control_design_id:
                state = self.env['control.design'].search([('id','=',i.id)]).state
                if state == 'design':
                    status += 25
                if state == 'in_progress':
                    status += 50
                if state == 'implemented':
                    status += 75
                if state == 'approved':
                    status += 100
            s.sudo().write({'control_status': status / len(s.control_design_id) if s.control_design_id else 0})
