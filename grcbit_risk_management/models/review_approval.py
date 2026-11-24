from odoo import Command, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ReviewApprovalMixin(models.AbstractModel):
    _name = 'grcbit.review.approval.mixin'
    _description = 'Review and Approval Workflow'

    review_date = fields.Date(string='Review Date', readonly=True, tracking=True, copy=False)
    next_review_date = fields.Date(string='Next Review Date', tracking=True)
    approved_by_id = fields.Many2one('hr.employee', string='Approved By', readonly=True, tracking=True, copy=False)
    approved_date = fields.Date(string='Approval Date', readonly=True, tracking=True, copy=False)
    obsoleted_date = fields.Date(string='Obsoleted Date', readonly=True, tracking=True, copy=False)

    def _review_state(self):
        return 'review' if self._name == 'risk.factor' else 'implemented'

    def _transition_values(self, state):
        if state not in (self._review_state(), 'approved', 'obsolete'):
            initial_state = 'draft' if self._name == 'risk.factor' else 'design'
            return {'approved_by_id': False, 'approved_date': False} if state == initial_state else {}
        employee = self.env.user.employee_id
        if not employee:
            raise UserError(self.env._("Your user must have an employee linked to the current company to change this status."))
        today = fields.Date.context_today(self)
        if state == self._review_state():
            return {
                'review_by_ids': [Command.link(employee.id)], 'review_date': today,
                'approved_by_id': False, 'approved_date': False,
            }
        if state == 'approved':
            return {'approved_by_id': employee.id, 'approved_date': today}
        return {'obsoleted_by_ids': [Command.link(employee.id)], 'obsoleted_date': today}

    @api.model_create_multi
    def create(self, vals_list):
        protected = {'review_by_ids', 'review_date', 'approved_by_id', 'approved_date', 'obsoleted_by_ids', 'obsoleted_date'}
        defaults = self.default_get(['state', 'next_review_date'])
        prepared = []
        employee_links = []
        for values in vals_list:
            vals = dict(values)
            if protected.intersection(vals):
                raise UserError(self.env._("Review and approval information is set by workflow transitions."))
            state = vals.get('state', defaults.get('state', 'draft'))
            if state in ('approved', 'obsolete') and vals.get('next_review_date', defaults.get('next_review_date')):
                raise UserError(self.env._("The next review date cannot be changed in an approved or obsolete record."))
            vals.update({key: False for key in protected - {'review_by_ids', 'obsoleted_by_ids'}})
            transition = self._transition_values(state)
            employee_links.append({
                key: transition.pop(key)
                for key in ('review_by_ids', 'obsoleted_by_ids') if key in transition
            })
            vals.update(transition)
            prepared.append(vals)
        context = dict(self.env.context)
        context.pop('default_review_by_ids', None)
        context.pop('default_obsoleted_by_ids', None)
        records = super(ReviewApprovalMixin, self.with_context(context)).create(prepared)
        for record, links in zip(records, employee_links):
            if links:
                super(ReviewApprovalMixin, record.sudo()).write(links)
        return records

    def write(self, vals):
        protected = {'review_by_ids', 'review_date', 'approved_by_id', 'approved_date', 'obsoleted_by_ids', 'obsoleted_date'}
        if protected.intersection(vals):
            raise UserError(self.env._("Review and approval information is set by workflow transitions."))
        if 'next_review_date' in vals and any(record.state in ('approved', 'obsolete') for record in self):
            raise UserError(self.env._("The next review date cannot be changed in an approved or obsolete record."))
        state = vals.get('state')
        transitioning = self.filtered(lambda record: state and record.state != state)
        unchanged = self - transitioning
        if transitioning:
            transition = self._transition_values(state)
            links = {
                key: transition.pop(key)
                for key in ('review_by_ids', 'obsoleted_by_ids') if key in transition
            }
            super(ReviewApprovalMixin, transitioning).write({**vals, **transition})
            if links:
                super(ReviewApprovalMixin, transitioning.sudo()).write(links)
        if unchanged:
            super(ReviewApprovalMixin, unchanged).write(vals)
        return True

    @api.constrains('review_date', 'next_review_date')
    def _check_review_dates(self):
        for record in self:
            if record.review_date and record.next_review_date and record.next_review_date < record.review_date:
                raise ValidationError(self.env._("The next review cannot be earlier than the review date."))
