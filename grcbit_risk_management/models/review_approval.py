from odoo import Command, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class ApproverAccessMixin(models.AbstractModel):
    _name = 'grcbit.approver.access.mixin'
    _description = 'Independent Approval Access'

    submitted_by_user_id = fields.Many2one(
        'res.users', string='Submitted By', readonly=True, tracking=True, copy=False,
    )

    def _prepare_approval_create(self, vals_list):
        prepared = [dict(vals) for vals in vals_list]
        default_state = self.default_get(['state']).get('state', 'draft')
        for vals in prepared:
            if not self.env.su and (
                vals.get('state', default_state) != 'draft'
                or {'submitted_by_user_id', 'create_uid', 'approved_by_id', 'approved_date'} & vals.keys()
                or {'default_create_uid', 'default_submitted_by_user_id',
                    'default_approved_by_id', 'default_approved_date'} & self.env.context.keys()
            ):
                raise AccessError(self.env._("Records must be created in draft without approval metadata."))
            vals['submitted_by_user_id'] = False
        return prepared

    def _prepare_approval_write(self, vals):
        if self.env.su:
            return vals
        approver_group = {
            'risk.factor': 'grcbit_base.group_risk_register_approver',
            'organizational.profile': 'grcbit_base.group_organizational_context_approver',
        }[self._name]
        if {'submitted_by_user_id', 'create_uid'} & vals.keys():
            raise AccessError(self.env._("Submission metadata cannot be edited directly."))
        contributor = self.env.user.has_group('grcbit_base.group_risk_contributor')
        if self._name == 'organizational.profile':
            contributor |= self.env.user.has_group('grcbit_base.group_isms_contributor')
        if not contributor and (
            not self.env.user.has_group(approver_group) or vals != {'state': 'approved'}
        ):
            raise AccessError(self.env._("This role can only approve submitted records."))
        state = vals.get('state')
        transitioning = self.filtered(lambda record: state and record.state != state)
        if state == 'approved':
            if not self.env.user.has_group(approver_group):
                raise AccessError(self.env._("The corresponding approver role is required."))
            for record in self:
                if record.state != 'review' or not record.submitted_by_user_id:
                    raise AccessError(self.env._("Only submitted records in review can be approved."))
                if self.env.user in (record.create_uid | record.submitted_by_user_id):
                    raise AccessError(self.env._("The approver must differ from the creator and submitter."))
        elif state == 'review' and transitioning:
            if any(record.state != 'draft' for record in self):
                raise UserError(self.env._("Only draft records can be submitted for review."))
            vals = dict(vals, submitted_by_user_id=self.env.user.id)
        elif state == 'draft' and transitioning:
            vals = dict(vals, submitted_by_user_id=False)
        return vals


class ReviewApprovalMixin(models.AbstractModel):
    _name = 'grcbit.review.approval.mixin'
    _description = 'Review and Approval Workflow'

    review_date = fields.Date(string='Review Date', readonly=True, tracking=True, copy=False)
    next_review_date = fields.Date(string='Next Review Date', tracking=True)
    approved_by_id = fields.Many2one('res.users', string='Approved By', readonly=True, tracking=True, copy=False)
    approved_date = fields.Date(string='Approval Date', readonly=True, tracking=True, copy=False)
    obsoleted_date = fields.Date(string='Obsoleted Date', readonly=True, tracking=True, copy=False)

    def _review_state(self):
        return 'review' if self._name == 'risk.factor' else 'implemented'

    def _transition_values(self, state):
        if state not in (self._review_state(), 'approved', 'obsolete'):
            initial_state = 'draft' if self._name == 'risk.factor' else 'design'
            return {'approved_by_id': False, 'approved_date': False} if state == initial_state else {}
        user = self.env.user
        today = fields.Date.context_today(self)
        if state == self._review_state():
            return {
                'review_by_ids': [Command.link(user.id)], 'review_date': today,
                'approved_by_id': False, 'approved_date': False,
            }
        if state == 'approved':
            return {'approved_by_id': user.id, 'approved_date': today}
        return {'obsoleted_by_ids': [Command.link(user.id)], 'obsoleted_date': today}

    @api.model_create_multi
    def create(self, vals_list):
        protected = {'review_by_ids', 'review_date', 'approved_by_id', 'approved_date', 'obsoleted_by_ids', 'obsoleted_date'}
        defaults = self.default_get(['state', 'next_review_date'])
        prepared = []
        user_links = []
        for values in vals_list:
            vals = dict(values)
            if protected.intersection(vals):
                raise UserError(self.env._("Review and approval information is set by workflow transitions."))
            state = vals.get('state', defaults.get('state', 'draft'))
            if state in ('approved', 'obsolete') and vals.get('next_review_date', defaults.get('next_review_date')):
                raise UserError(self.env._("The next review date cannot be changed in an approved or obsolete record."))
            vals.update({key: False for key in protected - {'review_by_ids', 'obsoleted_by_ids'}})
            transition = self._transition_values(state)
            user_links.append({
                key: transition.pop(key)
                for key in ('review_by_ids', 'obsoleted_by_ids') if key in transition
            })
            vals.update(transition)
            prepared.append(vals)
        context = dict(self.env.context)
        context.pop('default_review_by_ids', None)
        context.pop('default_obsoleted_by_ids', None)
        records = super(ReviewApprovalMixin, self.with_context(context)).create(prepared)
        for record, links in zip(records, user_links):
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
