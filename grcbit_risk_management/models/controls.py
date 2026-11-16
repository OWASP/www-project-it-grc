# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import date


class ControlType(models.Model):
    _name = 'control.type'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Inventory'
    name = fields.Char(string='Control Type', required=True, translate=True, help="Attribute to view controls from the perspective of when and how the control modifies the risk with regard to the occurrence of an information security event.")
    description = fields.Html(string='Description', required=True, translate=True, help="Control type is an attribute to view controls from the perspective of when and how the control modifies the risk with regard to the occurrence of an information security event.")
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
    description = fields.Html(string='Description', required=True, translate=True, help="Information security properties is an attribute to view controls from the perspective of which characteristic of information the control safeguards.")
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
    description = fields.Html(string='Description', required=True, translate=True, help=" Cybersecurity concepts is an attribute to view controls from the perspective of the association of controls to cybersecurity concepts.")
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
    description = fields.Html(string='Description')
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
    comment = fields.Html(string='Comment/Description')
    control_design_id = fields.Many2one('control.design')
    #responsible_id = fields.Many2one('hr.employee', string='Responsible', required=True, tracking=True)
    active = fields.Boolean(default=True)

class SecurityDomain(models.Model):
    _name = 'security.domain'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Data Inventory'
    name = fields.Char(string='Security Domain', required=True, translate=True, help="Security domains is an attribute to view controls from the perspective of four information security domains: Governance and Ecosystem, Asset Management, Threat and Vulnerability Management, and Protective Processes.")
    description = fields.Html(string='Description', required=True, translate=True, help="Security domains is an attribute to view controls from the perspective of four information security domains: Governance and Ecosystem, Asset Management, Threat and Vulnerability Management, and Protective Processes.")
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
    description = fields.Html(string=_('Description'), required=True, translate=True, help="Operational capabilities is an attribute to view controls from the practitioner's perspective of information security operational aspects and capabilities.")
    active = fields.Boolean(default=True)
    _name_uniq = models.Constraint(
        'UNIQUE (name)',
        _("The operational capability name already exists."),
    )

class ActivityControl(models.Model):
    _name = 'activity.control'

    name = fields.Char(string="Activity")
    description = fields.Html(string="Description")
    control_design_id = fields.Many2one('control.design', string="Control")
    responsible_id = fields.Many2one('hr.employee', string='Responsible', required=True)
    policy = fields.Char(string="Policy")
    policy_upload = fields.Binary(string="Policy Document", attachment=True)
    #iso_control_id = fields.Many2many('iso.control', string='ISO Control', help="Related ISO 27001 controls")

class ControlDesing(models.Model):
    _name = 'control.design'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    _description = 'Control Design'
    _order = 'control_id'
    _rec_name = 'display_name'

    state = fields.Selection([
        ('draft','Draft'),                             #25 %
        ('designed','Designed'),                       #50 %
        ('implemented','Implemented'),                 #75 %
        ('approved','Approved')],                      #100%
        string='Status', 
        default='draft', 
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
    risk_factor_id = fields.Many2many('risk.factor', string='Risk Factor', tracking=True, help="Collective name for circumstances affecting the likelihood or impact of a security risk.")
    display_name = fields.Char(string='Control', compute='_compute_display_name')
    name = fields.Char(string='Control Title', required=True, help="Short name of the control")
    control_line_ids = fields.One2many('control.line', 'control_design_id', string='Control Guide')
    estimated_date = fields.Date(string='Estimated Implementation Date', help="Implementation control estimated date.")
    description = fields.Html(string='Purpose', required=True, help="What the control is. Why the control should be implemented. How the control should be implemented.")
    control = fields.Char(string="Control", help="What the control is")
    evidence_guide = fields.Text(string='Evidence Guide')
    responsible_id = fields.Many2one('hr.employee', string='Responsible', required=True, tracking=True)
    is_key_control = fields.Boolean(string='Key Control', tracking=True)
    control_type_id = fields.Many2many('control.type', string='Control Type', required=True, help="Attribute to view controls from the perspective of when and how the control modifies the risk with regard to the occurrence of an information security event.")
    security_property_id = fields.Many2many('security.property', string='Security Property', required=True, help="Information security properties is an attribute to view controls from the perspective of which characteristic of information the control safeguards.")
    cybersecurity_concept_id = fields.Many2many('cybersecurity.concept', string='Cybersecurity Concept', required=True, help="Cybersecurity concepts is an attribute to view controls from the perspective of the association of controls to cybersecurity concepts.")
    operational_capability_id = fields.Many2many('operational.capability', string='Operational Capability', required=True, help="Operational capabilities is an attribute to view controls from the practitioner's perspective of information security operational aspects and capabilities.")
    security_domain_id = fields.Many2many('security.domain', string='Security Domain', required=True, help="Security domains is an attribute to view controls from the perspective of four information security domains: Governance and Ecosystem, Asset Management, Threat and Vulnerability Management, and Protective Processes.")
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
    can_write = fields.Boolean(string="Puede editar Approval", compute="edit_now")
    draft_control = fields.Boolean(string="Puede editar Draft", compute="edit_now")

    draft_comment = fields.Html(string="Draft Comment")
    design_comment = fields.Html(string="Design Comment")
    implemented_comment = fields.Html(string="Implemented Comment")
    approved_comment = fields.Html(string="Approved Comment")

    @api.depends('state')
    def edit_now(self):
        for rec in self:
            is_approval = self.env.user.has_group('grcbit_risk_management.group_control_approval')
            if  is_approval == True and rec.state == 'implemented':
                rec.can_write = True
            else:
                rec.can_write = False
            is_draft = self.env.user.has_group('grcbit_risk_management.group_control_draft')
            if is_draft == True and rec.state == 'draft':
                rec.draft_control = True
            else:
                rec.draft_control = False


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['control_id'] = self.env['ir.sequence'].next_by_code('control.id.sequence')
        controls = super().create(vals_list)
        controls.mapped('risk_factor_id')._recompute_residual_risk()
        return controls

    @api.depends('control_id','name')
    def _compute_display_name(self):
        for i in self:
            i.display_name = i.control_id 

    def action_draft(self):
        self.state = 'draft'
        self.design_date = ''
        self.implementation_date = ''
        self.approve_date = ''
        self._status_control(self.id)

    def action_design(self):
        self.state = 'designed'
        self.design_date = date.today()
        self._status_control(self.id)

    def action_implemented(self):
        self.sudo().state = 'implemented'
        self.sudo().implementation_date = date.today()
        self.sudo()._status_control(self.id)

    def action_approved(self):
        if not self.control_design_criteria_id:
            raise ValidationError("You should evaluate Design Criteria")
        else:
            if not self.control_evaluation_criteria_id:
                raise ValidationError("You should evaluate Implementation Criteria")
            else:
                self.state = 'approved'
                self.approve_date = date.today()
                self._status_control(self.id)

    def action_rejected(self):
        self.state = 'designed'
        self.rejected_date = date.today()

    def write(self, vals):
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
                if state == 'draft':
                    status += 25
                if state == 'designed':
                    status += 50
                if state == 'implemented':
                    status += 75
                if state == 'approved':
                    status += 100
            s.sudo().write({'control_status':status / len(s.control_design_id)})
