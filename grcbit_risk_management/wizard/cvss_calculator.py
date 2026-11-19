from cvss import CVSS3, CVSS4

from odoo import api, fields, models
from odoo.exceptions import UserError


IMPACT_CHOICES = [('none', 'None (N)'), ('low', 'Low (L)'), ('high', 'High (H)')]


class CVSSCalculator(models.TransientModel):
    _name = 'cvss.calculator'
    _description = 'CVSS Calculator'

    step = fields.Selection(
        [('version', 'Version'), ('metrics', 'Metrics')], default='version', required=True,
    )
    version = fields.Selection(
        [('3.1', 'CVSS 3.1'), ('4.0', 'CVSS 4.0')], string='CVSS Version',
    )
    attack_vector = fields.Selection([
        ('network', 'Network (N)'), ('adjacent', 'Adjacent (A)'),
        ('local', 'Local (L)'), ('physical', 'Physical (P)'),
    ], string='Attack Vector (AV)', default='network', required=True)
    attack_complexity = fields.Selection([
        ('low', 'Low (L)'), ('high', 'High (H)'),
    ], string='Attack Complexity (AC)', default='low', required=True)
    attack_requirements = fields.Selection([
        ('none', 'None (N)'), ('present', 'Present (P)'),
    ], string='Attack Requirements (AT)', default='none')
    privileges_required = fields.Selection([
        ('none', 'None (N)'), ('low', 'Low (L)'), ('high', 'High (H)'),
    ], string='Privileges Required (PR)', default='none', required=True)
    user_interaction = fields.Selection([
        ('none', 'None (N)'), ('required', 'Required (R)'),
    ], string='User Interaction (UI)', default='none')
    user_interaction_v4 = fields.Selection([
        ('none', 'None (N)'), ('passive', 'Passive (P)'), ('active', 'Active (A)'),
    ], string='User Interaction (UI)', default='none')
    scope = fields.Selection([
        ('unchanged', 'Unchanged (U)'), ('changed', 'Changed (C)'),
    ], string='Scope (S)', default='unchanged')
    confidentiality = fields.Selection(IMPACT_CHOICES, string='Confidentiality (C)', default='none')
    integrity = fields.Selection(IMPACT_CHOICES, string='Integrity (I)', default='none')
    availability = fields.Selection(IMPACT_CHOICES, string='Availability (A)', default='none')
    vulnerable_confidentiality = fields.Selection(
        IMPACT_CHOICES, string='Vulnerable System Confidentiality (VC)', default='none',
    )
    vulnerable_integrity = fields.Selection(
        IMPACT_CHOICES, string='Vulnerable System Integrity (VI)', default='none',
    )
    vulnerable_availability = fields.Selection(
        IMPACT_CHOICES, string='Vulnerable System Availability (VA)', default='none',
    )
    subsequent_confidentiality = fields.Selection(
        IMPACT_CHOICES, string='Subsequent System Confidentiality (SC)', default='none',
    )
    subsequent_integrity = fields.Selection(
        IMPACT_CHOICES, string='Subsequent System Integrity (SI)', default='none',
    )
    subsequent_availability = fields.Selection(
        IMPACT_CHOICES, string='Subsequent System Availability (SA)', default='none',
    )
    score = fields.Float(string='Score', digits=(2, 1), compute='_compute_cvss', store=True)
    vector = fields.Char(string='Vector', compute='_compute_cvss', store=True)
    risk_factor_id = fields.Many2one(
        'risk.factor', string='Risk Factor',
        default=lambda self: self.env.context.get('active_id')
        if self.env.context.get('active_model') == 'risk.factor' else False,
    )

    @api.depends(
        'version', 'attack_vector', 'attack_complexity', 'attack_requirements',
        'privileges_required', 'user_interaction', 'user_interaction_v4', 'scope',
        'confidentiality', 'integrity', 'availability', 'vulnerable_confidentiality',
        'vulnerable_integrity', 'vulnerable_availability', 'subsequent_confidentiality',
        'subsequent_integrity', 'subsequent_availability',
    )
    def _compute_cvss(self):
        codes = {
            'network': 'N', 'adjacent': 'A', 'local': 'L', 'physical': 'P',
            'low': 'L', 'high': 'H', 'none': 'N', 'required': 'R',
            'present': 'P', 'passive': 'P', 'active': 'A',
            'unchanged': 'U', 'changed': 'C',
        }
        for wizard in self:
            wizard.vector = False
            wizard.score = 0.0
            metrics = [
                ('AV', wizard.attack_vector), ('AC', wizard.attack_complexity),
            ]
            if wizard.version == '3.1':
                metrics += [
                    ('PR', wizard.privileges_required), ('UI', wizard.user_interaction),
                    ('S', wizard.scope), ('C', wizard.confidentiality),
                    ('I', wizard.integrity), ('A', wizard.availability),
                ]
            elif wizard.version == '4.0':
                metrics += [
                    ('AT', wizard.attack_requirements), ('PR', wizard.privileges_required),
                    ('UI', wizard.user_interaction_v4),
                    ('VC', wizard.vulnerable_confidentiality), ('VI', wizard.vulnerable_integrity),
                    ('VA', wizard.vulnerable_availability), ('SC', wizard.subsequent_confidentiality),
                    ('SI', wizard.subsequent_integrity), ('SA', wizard.subsequent_availability),
                ]
            else:
                continue
            if not all(value in codes for _, value in metrics):
                continue
            vector = 'CVSS:%s/%s' % (
                wizard.version, '/'.join('%s:%s' % (name, codes[value]) for name, value in metrics),
            )
            wizard.vector = vector
            wizard.score = (
                CVSS3(vector).scores()[0] if wizard.version == '3.1'
                else CVSS4(vector).base_score
            )

    def _reopen(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._('CVSS Calculator'),
            'res_model': self._name,
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
            'context': dict(self.env.context),
        }

    def action_next(self):
        self.ensure_one()
        if not self.version:
            raise UserError(self.env._('Select a CVSS version.'))
        self.step = 'metrics'
        return self._reopen()

    def action_back(self):
        self.ensure_one()
        self.step = 'version'
        return self._reopen()

    def accept_done(self):
        self.ensure_one()
        if (not self.risk_factor_id.exists()
                or self.env.context.get('active_model') != 'risk.factor'
                or self.env.context.get('active_id') != self.risk_factor_id.id):
            raise UserError(self.env._('Open the CVSS calculator from a risk factor.'))
        if self.risk_factor_id.state == 'approved':
            raise UserError(self.env._('An approved risk factor cannot be modified.'))
        if self.step != 'metrics' or not self.vector:
            raise UserError(self.env._('Complete the CVSS evaluation before saving.'))
        self.risk_factor_id.write({'vector': self.vector, 'score': self.score})
        return {'type': 'ir.actions.act_window_close'}
