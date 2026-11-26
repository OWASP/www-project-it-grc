from datetime import timedelta

from lxml import etree

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user


class TestReviewApproval(TransactionCase):
    def test_responsibility_and_workflow_fields_use_users(self):
        for model, field_names in (
            ('risk.factor', ('responsible', 'review_by_ids', 'approved_by_id', 'obsoleted_by_ids')),
            ('control.design', ('responsible_id', 'review_by_ids', 'approved_by_id', 'obsoleted_by_ids')),
            ('activity.control', ('responsible_id',)),
            ('organizational.profile', ('approved_by_id',)),
            ('company.objective', ('owner_id',)),
            ('company.risk', ('owner_id',)),
        ):
            for name in field_names:
                with self.subTest(model=model, field=name):
                    self.assertEqual(self.env[model]._fields[name].comodel_name, 'res.users')

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(
            cls.env, login='workflow_reviewer',
            groups='base.group_user,grcbit_base.group_risk_contributor,grcbit_base.group_control_manager',
        )
        cls.employee = cls.user
        cls.approver = new_test_user(
            cls.env, login='workflow_control_approver',
            groups='base.group_user,grcbit_base.group_control_approver,grcbit_base.group_risk_register_approver',
        )
        cls.approver_employee = cls.approver
        cls.owner = cls.env.user
        cls.admin_employee = cls.env.ref('base.user_admin')
        cls.risk_values = {
            'name': 'Workflow risk',
            'consequence': 'Consequence',
            'impact_level_id': cls.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': cls.env.ref('grcbit_risk_management.probability_level_1').id,
            'responsible': cls.owner.id,
            'quantification': 1,
        }
        cls.control_values = {
            'name': 'Workflow control', 'description': 'Purpose', 'responsible_id': cls.owner.id,
            'control_design_criteria_id': cls.env.ref('grcbit_risk_management.control_design_criteria_1').id,
            'control_evaluation_criteria_id': cls.env.ref('grcbit_risk_management.control_evaluation_criteria_1').id,
        }

    def test_workflows_and_readonly_fields(self):
        for model, values, review_state in (
            ('risk.factor', self.risk_values, 'review'),
            ('control.design', self.control_values, 'implemented'),
        ):
            with self.subTest(model=model):
                record = self.env[model].with_user(self.user).create(values)
                today = fields.Date.context_today(record)
                if model == 'risk.factor':
                    record.next_review_date = today + timedelta(days=10)
                if model == 'control.design':
                    record.action_design()
                    with Form(record, view='grcbit_risk_management.control_design_form') as form:
                        with self.assertRaises(AssertionError):
                            form.next_review_date = today + timedelta(days=11)
                record.write({'state': review_state})
                record.next_review_date = today + timedelta(days=10)
                self.assertEqual(record.review_by_ids, self.employee)
                self.assertEqual(record.review_date, today)
                data = record.web_read({
                    'review_by_ids': {'fields': {'display_name': {}}},
                })
                self.assertEqual(data[0]['review_by_ids'][0]['display_name'], self.employee.name)
                with self.assertRaises(ValidationError), self.env.cr.savepoint():
                    record.next_review_date = today - timedelta(days=1)
                for field in ('review_date', 'approved_date', 'obsoleted_date', 'review_by_ids', 'obsoleted_by_ids', 'approved_by_id'):
                    with self.assertRaises(UserError), self.env.cr.savepoint():
                        record.write({field: False})
                record.with_user(self.approver).write({'state': 'approved'})
                self.assertEqual(record.approved_by_id, self.approver_employee)
                self.assertEqual(record.approved_date, today)
                form_id = 'risk_factor_form' if model == 'risk.factor' else 'control_design_form'
                with Form(record, view='grcbit_risk_management.' + form_id) as form:
                    with self.assertRaises(AssertionError):
                        form.next_review_date = today + timedelta(days=20)
                with self.assertRaises(UserError), self.env.cr.savepoint():
                    record.next_review_date = today + timedelta(days=20)
                record.action_obsolete()
                self.assertEqual(record.obsoleted_by_ids, self.employee)
                self.assertEqual(record.obsoleted_date, today)
                data = record.web_read({
                    'obsoleted_by_ids': {'fields': {'display_name': {}}},
                })
                self.assertEqual(data[0]['obsoleted_by_ids'][0]['display_name'], self.employee.name)
                self.assertFalse(record.active)
                with self.assertRaises(UserError), self.env.cr.savepoint():
                    record.next_review_date = today + timedelta(days=20)
                if model == 'risk.factor':
                    record.action_reset_draft()
                else:
                    record.action_draft()
                self.assertTrue(record.active)
                self.assertFalse(record.approved_by_id or record.approved_date)
                if model == 'risk.factor':
                    record.next_review_date = today + timedelta(days=20)
                else:
                    with self.assertRaises(UserError), self.env.cr.savepoint():
                        record.next_review_date = today + timedelta(days=20)

    def test_multiple_actors_and_bulk_state_writes(self):
        first = self.admin_employee
        for model, values, review_state in (
            ('risk.factor', self.risk_values, 'review'),
            ('control.design', self.control_values, 'implemented'),
        ):
            with self.subTest(model=model):
                records = self.env[model].with_user(first).sudo().create([values.copy(), values.copy()])
                if model == 'control.design':
                    records.action_design()
                records[0].write({'state': review_state})
                first_review_date = records[0].review_date
                records[1:].with_user(self.user).write({'state': review_state})
                self.assertEqual(records[0].review_by_ids, first)
                self.assertEqual(records[0].review_date, first_review_date)
                self.assertEqual(records[1].sudo().review_by_ids, self.employee)
                records.write({'state': 'draft' if model == 'risk.factor' else 'design'})
                if model == 'control.design':
                    records.write({'control_design_criteria_id': self.control_values['control_design_criteria_id']})
                    records.with_user(self.user).action_design()
                records.with_user(self.user).write({'state': review_state})
                self.assertEqual(set(records[0].review_by_ids.ids), set((first | self.employee).ids))
                records.action_obsolete()
                records.write({'state': 'draft' if model == 'risk.factor' else 'design', 'active': True})
                records.with_user(self.user).action_obsolete()
                for record in records:
                    self.assertEqual(set(record.obsoleted_by_ids.ids), set((first | self.employee).ids))

    def test_user_without_employee_and_direct_create(self):
        user = new_test_user(
            self.env, login='workflow_no_employee',
            groups='base.group_user,grcbit_base.group_risk_contributor,grcbit_base.group_control_manager',
        )
        for model, values, review_state in (
            ('risk.factor', self.risk_values, 'review'),
            ('control.design', self.control_values, 'implemented'),
        ):
            with self.subTest(model=model):
                record = self.env[model].with_user(user).create(values)
                if model == 'control.design':
                    record.action_design()
                record.write({'state': review_state})
                self.assertEqual(record.review_by_ids, user)
                if model == 'risk.factor':
                    record.with_user(self.approver).write({'state': 'approved'})
                    self.assertEqual(record.approved_by_id, self.approver)
                record.write({'state': 'obsolete'})
                self.assertEqual(record.obsoleted_by_ids, user)
                with self.assertRaises(AccessError), self.env.cr.savepoint():
                    self.env[model].with_user(self.user).create({**values, 'state': 'approved'})
                with self.assertRaises(UserError), self.env.cr.savepoint():
                    self.env[model].create({**values, 'approved_date': fields.Date.today()})
                record = self.env[model].with_context(
                    default_review_by_ids=[(4, self.employee.id)],
                    default_approved_date='2000-01-01',
                ).create(values)
                self.assertFalse(record.review_by_ids or record.approved_date)

    def test_review_tabs(self):
        for model, xmlid in (
            ('risk.factor', 'risk_factor_form'),
            ('control.design', 'control_design_form'),
        ):
            view = self.env[model].get_view(self.env.ref('grcbit_risk_management.' + xmlid).id, 'form')
            arch = etree.fromstring(view['arch'])
            page = arch.xpath("//page[@name='review_approval']")
            self.assertEqual(len(page), 1)
            for name in ('review_by_ids', 'review_date', 'approved_by_id', 'approved_date', 'obsoleted_by_ids', 'obsoleted_date'):
                nodes = page[0].xpath(".//field[@name='%s']" % name)
                self.assertEqual(len(nodes), 1)
                self.assertIn('1', nodes[0].get('readonly', ''))
            next_date = page[0].xpath(".//field[@name='next_review_date']")[0]
            if model == 'risk.factor':
                self.assertIn('approved', next_date.get('readonly'))
                self.assertIn('obsolete', next_date.get('readonly'))
            else:
                self.assertIn("state != 'implemented'", next_date.get('readonly'))

    def test_control_buttons_follow_workflow(self):
        control = self.env['control.design'].with_user(self.user).create({
            **self.control_values,
            'control_design_criteria_id': self.env.ref('grcbit_risk_management.control_design_criteria_1').id,
            'control_evaluation_criteria_id': self.env.ref('grcbit_risk_management.control_evaluation_criteria_1').id,
        })
        control.action_design()
        control.action_implemented()
        self.assertEqual(control.review_by_ids, self.employee)
        control.with_user(self.approver).action_approved()
        self.assertEqual(control.approved_by_id, self.approver_employee)
        self.assertEqual(control.approve_date, control.approved_date)
        control.action_obsolete()
        control.action_draft()
        self.assertFalse(control.approve_date)

    def test_spanish_labels(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for model, xmlid in (
            ('risk.factor', 'risk_factor_form'),
            ('control.design', 'control_design_form'),
        ):
            for lang in ('es_ES', 'es_MX'):
                with self.subTest(model=model, lang=lang):
                    labels = self.env[model].with_context(lang=lang).fields_get([
                        'review_by_ids', 'review_date', 'next_review_date', 'approved_by_id',
                        'approved_date', 'obsoleted_by_ids', 'obsoleted_date',
                    ])
                    self.assertEqual(
                        [labels[name]['string'] for name in (
                            'review_by_ids', 'review_date', 'next_review_date', 'approved_by_id',
                            'approved_date', 'obsoleted_by_ids', 'obsoleted_date',
                        )],
                        ['Revisado por', 'Fecha Revisión', 'Próxima Revisión', 'Aprobador',
                         'Fecha Aprobación', 'Marcado obsoleto por', 'Fecha de obsolescencia'],
                    )
                    view = self.env.ref('grcbit_risk_management.' + xmlid).with_context(lang=lang)
                    page = etree.fromstring(view.arch_db.encode()).xpath("//page[@name='review_approval']")[0]
                    self.assertEqual(page.get('string'), 'Revisión y aprobación')


class TestIndependentApprovers(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.maker = new_test_user(
            cls.env, login='independent_maker',
            groups='base.group_user,grcbit_base.group_risk_manager,'
                   'grcbit_base.group_risk_register_approver,'
                   'grcbit_base.group_organizational_context_approver',
        )
        cls.submitter = new_test_user(
            cls.env, login='independent_submitter',
            groups='base.group_user,grcbit_base.group_risk_contributor,'
                   'grcbit_base.group_risk_register_approver,'
                   'grcbit_base.group_organizational_context_approver',
        )
        cls.risk_approver = new_test_user(
            cls.env, login='independent_risk_approver',
            groups='base.group_user,grcbit_base.group_risk_register_approver',
        )
        cls.context_approver = new_test_user(
            cls.env, login='independent_context_approver',
            groups='base.group_user,grcbit_base.group_organizational_context_approver',
        )
        cls.cases = (
            ('risk.factor', {
                'name': 'Independent risk', 'consequence': 'Test', 'quantification': 1,
                'impact_level_id': cls.env.ref('grcbit_risk_management.impact_level_1').id,
                'probability_level_id': cls.env.ref('grcbit_risk_management.probability_level_1').id,
            }, cls.risk_approver, cls.context_approver),
            ('organizational.profile', {'name': 'Independent context'},
             cls.context_approver, cls.risk_approver),
        )

    def test_independent_approval_and_role_isolation(self):
        for model, values, approver, wrong_approver in self.cases:
            with self.subTest(model=model):
                record = self.env[model].with_user(self.maker).create(values)
                with self.assertRaises(AccessError), self.env.cr.savepoint():
                    record.with_user(approver).action_approve()
                record.with_user(self.submitter).action_submit_review()
                self.assertEqual(record.submitted_by_user_id, self.submitter)
                for user in (self.maker, self.submitter, wrong_approver):
                    with self.assertRaises(AccessError), self.env.cr.savepoint():
                        record.with_user(user).write({'state': 'approved'})
                review = record.with_user(approver)
                self.assertFalse(self.env[model].with_user(approver).has_access('create'))
                self.assertFalse(self.env[model].with_user(approver).has_access('unlink'))
                for vals in ({'name': 'Denied'}, {'state': 'draft'}, {'state': 'obsolete'},
                             {'state': 'approved', 'name': 'Denied'}):
                    with self.assertRaises(AccessError), self.env.cr.savepoint():
                        review.write(vals)
                review.action_approve()
                self.assertEqual(record.approved_by_id, approver)
                self.assertEqual(record.approved_date, fields.Date.context_today(record))
                record.with_user(self.submitter).action_reset_draft()
                self.assertFalse(record.submitted_by_user_id or record.approved_by_id or record.approved_date)

    def test_self_submission_and_metadata_cannot_bypass_approval(self):
        for model, values, approver, _wrong_approver in self.cases:
            with self.subTest(model=model):
                record = self.env[model].with_user(self.maker).create(values)
                record.action_submit_review()
                with self.assertRaises(AccessError), self.env.cr.savepoint():
                    record.action_approve()
                for vals in ({'submitted_by_user_id': approver.id}, {'create_uid': approver.id},
                             {'approved_by_id': approver.id}, {'approved_date': '2000-01-01'}):
                    error = UserError if model == 'risk.factor' and (
                        {'approved_by_id', 'approved_date'} & vals.keys()
                    ) else AccessError
                    with self.assertRaises(error), self.env.cr.savepoint():
                        record.with_user(self.submitter).write(vals)
                for vals in ({'state': 'approved'}, {'state': 'review'}, {'create_uid': approver.id},
                             {'submitted_by_user_id': approver.id}, {'approved_by_id': approver.id}):
                    with self.assertRaises(AccessError), self.env.cr.savepoint():
                        self.env[model].with_user(self.submitter).create({**values, **vals})
                for defaults in ({'default_state': 'approved'}, {'default_create_uid': approver.id},
                                 {'default_submitted_by_user_id': approver.id},
                                 {'default_approved_by_id': approver.id}):
                    with self.assertRaises(AccessError), self.env.cr.savepoint():
                        self.env[model].with_user(self.submitter).with_context(**defaults).create(values)

    def test_batches_preserve_submitter_and_reject_legacy_reviews(self):
        for model, values, approver, _wrong_approver in self.cases:
            with self.subTest(model=model):
                records = self.env[model].with_user(self.maker).create([values.copy(), values.copy()])
                records[0].action_submit_review()
                with self.assertRaises(UserError), self.env.cr.savepoint():
                    records.with_user(self.submitter).action_submit_review()
                self.assertEqual(records[0].submitted_by_user_id, self.maker)
                records[1].with_user(self.submitter).action_submit_review()
                records.with_user(approver).write({'state': 'approved'})
                self.assertEqual(records.mapped('approved_by_id'), approver)
                legacy = self.env[model].sudo().create({**values, 'state': 'review'})
                with self.assertRaises(AccessError), self.env.cr.savepoint():
                    legacy.with_user(approver).action_approve()

    def test_manager_requires_explicit_approver_role(self):
        manager = new_test_user(
            self.env, login='independent_manager',
            groups='base.group_user,grcbit_base.group_risk_manager',
        )
        for model, values, approver, _wrong_approver in self.cases:
            with self.subTest(model=model):
                record = self.env[model].with_user(self.maker).create(values)
                record.with_user(self.submitter).action_submit_review()
                with self.assertRaises(AccessError), self.env.cr.savepoint():
                    record.with_user(manager).action_approve()
                record.with_user(approver).action_approve()
