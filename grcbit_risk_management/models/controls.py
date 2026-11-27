# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError, UserError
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
    name = fields.Char(string='Design Criteria', required=True, translate=True, help="Measure that maintains and/or modifies risk. Controls include, but are not limited to, any process, policy, device, practice or other conditions.")
    description = fields.Text(string='Description', required=True, translate=True, help="Measure that maintains and/or modifies risk. Controls include, but are not limited to, any process, policy, device, practice or other conditions.")
    active = fields.Boolean(default=True)
    _level_uniq = models.Constraint('UNIQUE (level)', 'The design criterion level already exists.')

    @api.constrains('level')
    def _check_level_nonnegative(self):
        if any(record.level < 0 for record in self):
            raise ValidationError(_("Design Criterion Level cannot be negative."))

class ControlEvaluationCriteria(models.Model):
    _name = 'control.evaluation.criteria'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Implementation Criteria'
    _order = 'level, id'

    level = fields.Integer(string='Level', required=True, default=1)
    name = fields.Char(string='Evaluation Criteria', required=True, translate=True, help="Measure that maintains and/or modifies risk. Controls include, but are not limited to, any process, policy, device, practice or other conditions.")
    description = fields.Text(string='Description', required=True, translate=True, help="Measure that maintains and/or modifies risk. Controls include, but are not limited to, any process, policy, device, practice or other conditions.")
    active = fields.Boolean(default=True)
    _level_uniq = models.Constraint('UNIQUE (level)', 'The effectiveness criterion level already exists.')

    @api.constrains('level')
    def _check_level_nonnegative(self):
        if any(record.level < 0 for record in self):
            raise ValidationError(_("Evaluation Criterion Level cannot be negative."))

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
    control_state = fields.Selection(related='control_design_id.state')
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
    control_draft_editable = fields.Boolean(related='control_design_id.draft_control')
    responsible_id = fields.Many2one('res.users', string='Responsible')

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
        string='Risk Register',
        tracking=True,
        help="Collective name for circumstances affecting the likelihood or impact of a security risk.",
    )
    it_inventory_ids = fields.Many2many('it.inventory', string='IT Systems')
    third_party_ids = fields.Many2many('third.party', string='Vendors')
    physical_location_ids = fields.Many2many('physical.location', string='Physical Locations')
    business_process_ids = fields.Many2many('business.process', string='Business Processes')
    display_name = fields.Char(string='Control', compute='_compute_display_name')
    name = fields.Char(string='Control Title', required=True, help="Short name of the control")
    control_line_ids = fields.One2many('control.line', 'control_design_id', string='Control Guide')
    estimated_date = fields.Date(string='Estimated Implementation Date', help="Implementation control estimated date.")
    next_review_date = fields.Date(copy=False)
    description = fields.Text(string='Purpose', required=True, help="What the control is. Why the control should be implemented. How the control should be implemented.")
    control = fields.Text(string="Control", help="What the control is")
    evidence_guide = fields.Text(string='Evidence Guide')
    responsible_id = fields.Many2one('res.users', string='Responsible', tracking=True)
    submitted_by_user_id = fields.Many2one(
        'res.users', string='Submitted By', readonly=True, copy=False, tracking=True,
    )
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
        'res.users', 'control_design_review_employee_rel', 'control_id', 'employee_id',
        string='Review By', readonly=True, tracking=True, copy=False,
    )
    obsoleted_by_ids = fields.Many2many(
        'res.users', 'control_design_obsoleted_employee_rel', 'control_id', 'employee_id',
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
        contributor = self.env.user.has_group('grcbit_base.group_control_contributor')
        approver = self.env.user.has_group('grcbit_base.group_control_approver')
        for rec in self:
            rec.can_write = approver and rec.state == 'implemented'
            rec.draft_control = contributor and rec.state == 'design'


    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [dict(vals) for vals in vals_list]
        defaults = self.default_get(['state', 'control_design_criteria_id', 'control_evaluation_criteria_id', 'next_review_date'])
        for vals in vals_list:
            state = vals.get('state', defaults.get('state', 'design'))
            if not self.env.su and (
                state != 'design' or {'submitted_by_user_id', 'create_uid'} & vals.keys()
                or 'default_create_uid' in self.env.context
            ):
                raise AccessError(self.env._("Controls must be created in design state without workflow metadata."))
            vals['submitted_by_user_id'] = False
            if state != 'implemented' and vals.get('next_review_date', defaults.get('next_review_date')):
                raise UserError(self.env._("The next review date can only be changed during review."))
            if state == 'in_progress' and not vals.get('control_design_criteria_id', defaults.get('control_design_criteria_id')):
                raise ValidationError(self.env._("Design evaluation is required to start implementation."))
            if state == 'approved' and not vals.get('control_evaluation_criteria_id', defaults.get('control_evaluation_criteria_id')):
                raise ValidationError(self.env._("Effectiveness evaluation is required for approval."))
            vals['control_id'] = self.env['ir.sequence'].next_by_code('control.id.sequence')
        controls = super().create(vals_list)
        controls.mapped('risk_factor_id').sudo()._recompute_residual_risk()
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

    def action_design(self):
        self.state = 'in_progress'
        self.design_date = date.today()

    def action_implemented(self):
        self.write({'state': 'implemented', 'implementation_date': fields.Date.context_today(self)})

    def action_approved(self):
        self.state = 'approved'

    def action_rejected(self):
        self.state = 'in_progress'
        self.rejected_date = date.today()

    def action_obsolete(self):
        self.write({'state': 'obsolete', 'active': False})

    def action_open_details(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._('Control Design'),
            'res_model': self._name,
            'res_id': self.id,
            'views': [(self.env.ref('grcbit_risk_management.control_design_form').id, 'form')],
            'target': 'current',
        }

    def write(self, vals):
        if not self.env.su:
            if {'submitted_by_user_id', 'create_uid'} & vals.keys():
                raise AccessError(self.env._("Control workflow metadata cannot be edited directly."))
            contributor = self.env.user.has_group('grcbit_base.group_control_contributor')
            approver = self.env.user.has_group('grcbit_base.group_control_approver')
            manager = self.env.user.has_group('grcbit_base.group_control_manager')
            if not contributor and (not approver or set(vals) - {
                'state', 'control_evaluation_criteria_id', 'next_review_date', 'rejected_date',
            }):
                raise AccessError(self.env._("You cannot edit this control."))
            state = vals.get('state')
            for record in self.filtered(lambda item: state and item.state != state):
                old = record.state
                if state == 'approved' or (old == 'implemented' and state == 'in_progress'):
                    if not approver or old != 'implemented':
                        raise AccessError(self.env._("Only a control approver can approve or reject a submitted control."))
                    if not record.submitted_by_user_id or self.env.user in (record.submitted_by_user_id | record.create_uid):
                        raise AccessError(self.env._("A control must be approved or rejected by someone other than its creator and submitter."))
                elif state == 'obsolete':
                    if not manager:
                        raise AccessError(self.env._("Only a control manager can mark a control obsolete."))
                elif not contributor or (old, state) not in {
                    ('design', 'in_progress'), ('in_progress', 'implemented'),
                    ('in_progress', 'design'), ('implemented', 'design'),
                    ('approved', 'design'), ('obsolete', 'design'),
                }:
                    raise AccessError(self.env._("This control workflow transition is not permitted."))
            if state == 'implemented' and any(record.state != state for record in self):
                if any(record.state == state for record in self):
                    raise UserError(self.env._("Submit already submitted controls separately."))
                vals = dict(vals, submitted_by_user_id=self.env.user.id)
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
            (risk_factors | self.mapped('risk_factor_id')).sudo()._recompute_residual_risk()
        return result

    def unlink(self):
        risk_factors = self.mapped('risk_factor_id')
        result = super().unlink()
        risk_factors.sudo()._recompute_residual_risk()
        return result
