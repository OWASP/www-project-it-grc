from datetime import date

from lxml import etree

from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user


class TestControlWorkflow(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(
            cls.env, login='control_workflow_manager',
            groups='base.group_user,grcbit_base.group_control_manager,grcbit_base.group_control_approver',
        )
        employee = cls.env['hr.employee'].create({'name': 'Reviewer', 'user_id': cls.user.id})
        cls.approver = new_test_user(
            cls.env, login='control_workflow_approver',
            groups='base.group_user,grcbit_base.group_control_approver',
        )
        cls.env['hr.employee'].create({'name': 'Approver', 'user_id': cls.approver.id})
        cls.criteria = cls.env.ref('grcbit_risk_management.control_design_criteria_1')
        cls.evaluation = cls.env.ref('grcbit_risk_management.control_evaluation_criteria_1')
        cls.control = cls.env['control.design'].with_user(cls.user).create({
            'name': 'Workflow control', 'description': 'Purpose',
            'responsible_id': employee.id,
        })

    def test_criteria_transitions_and_reset(self):
        self.assertEqual(self.control.state, 'design')
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.control.action_design()
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.control.write({'state': 'in_progress'})
        self.control.control_design_criteria_id = self.criteria
        self.control.action_design()
        self.assertEqual(self.control.state, 'in_progress')
        self.control.action_implemented()
        self.assertEqual(self.control.state, 'implemented')
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.control.with_user(self.approver).action_approved()
        self.control.control_evaluation_criteria_id = self.evaluation
        self.control.with_user(self.approver).action_approved()
        self.assertEqual(self.control.state, 'approved')
        self.control.action_draft()
        self.assertEqual(self.control.state, 'design')
        self.assertFalse(self.control.control_design_criteria_id)
        self.assertFalse(self.control.control_evaluation_criteria_id)
        self.assertFalse(self.control.approved_date)

    def test_form_editability_and_buttons(self):
        view = 'grcbit_risk_management.control_design_form'
        arch = etree.fromstring(self.env['control.design'].with_user(self.user).get_view(self.env.ref(view).id, 'form')['arch'])
        labels = {
            'action_design': 'Start Implementation',
            'action_implemented': 'Submit for Review',
            'action_approved': 'Approved',
        }
        for action, label in labels.items():
            self.assertEqual(arch.xpath("//button[@name='%s']/@string" % action), [label])
        self.assertIn('btn-danger', arch.xpath("//button[@name='action_rejected']/@class")[0])
        with Form(self.control, view=view) as form:
            form.name = 'Edited design'
            form.control_design_criteria_id = self.criteria
            with self.assertRaises(AssertionError):
                form.next_review_date = date(2030, 1, 1)
            with self.assertRaises(AssertionError):
                form.control_evaluation_criteria_id = self.evaluation
        self.control.action_design()
        with Form(self.control, view=view) as form:
            form.estimated_date = date(2030, 1, 1)
            with form.control_evidence_ids.new() as evidence:
                evidence.name = 'Implementation evidence'
            with self.assertRaises(AssertionError):
                form.name = 'Locked'
            with self.assertRaises(AssertionError):
                form.control_design_criteria_id = self.criteria
            with self.assertRaises(AssertionError):
                form.next_review_date = date(2030, 1, 1)
        self.control.action_implemented()
        self.assertEqual(self.control.control_evidence_ids.name, 'Implementation evidence')
        with Form(self.control, view=view) as form:
            form.control_evaluation_criteria_id = self.evaluation
            form.next_review_date = date(2030, 1, 1)
            with self.assertRaises(AssertionError):
                form.estimated_date = date(2030, 1, 2)
            with self.assertRaises(AssertionError):
                form.name = 'Locked'
        self.control.with_user(self.approver).action_approved()
        with Form(self.control, view=view) as form:
            with self.assertRaises(AssertionError):
                form.control_evaluation_criteria_id = self.evaluation
            with self.assertRaises(AssertionError):
                form.name = 'Locked'
        self.control.action_obsolete()
        with Form(self.control, view=view) as form:
            with self.assertRaises(AssertionError):
                form.name = 'Locked'

    def test_control_scope_form(self):
        view = 'grcbit_risk_management.control_design_form'
        fields = {
            'it_inventory_ids': self.env['it.inventory'].create({
                'name': 'Scope system', 'description': 'System',
                'environment': self.env['it.environment'].create({'name': 'Scope environment'}).id,
            }),
            'third_party_ids': self.env['third.party'].create({'name': 'Scope vendor', 'description': 'Vendor'}),
            'physical_location_ids': self.env['physical.location'].create({'name': 'Scope location', 'description': 'Location'}),
            'business_process_ids': self.env['business.process'].create({'process_name': 'Scope process'}),
        }
        arch = etree.fromstring(self.env['control.design'].with_user(self.user).get_view(
            self.env.ref(view).id, 'form',
        )['arch'])
        page = arch.xpath("//page[@name='control_scope']")
        self.assertEqual(len(page), 1)
        for field in ('risk_factor_id', *fields):
            self.assertEqual(len(arch.xpath(f"//field[@name='{field}']")), 1)
            self.assertEqual(len(page[0].xpath(f".//field[@name='{field}']")), 1)
        with Form(self.control, view=view) as form:
            for name, record in fields.items():
                getattr(form, name).add(record)
            form.control_design_criteria_id = self.criteria
        for name, record in fields.items():
            self.assertEqual(self.control[name], record)
        for state, transition in (
            ('in_progress', self.control.action_design),
            ('implemented', self.control.action_implemented),
            ('approved', self.control.with_user(self.approver).action_approved),
            ('obsolete', self.control.action_obsolete),
        ):
            if state == 'approved':
                self.control.control_evaluation_criteria_id = self.evaluation
            transition()
            self.assertEqual(self.control.state, state)
            with Form(self.control, view=view) as form:
                for name, record in fields.items():
                    with self.subTest(state=self.control.state, field=name):
                        with self.assertRaises(AssertionError):
                            getattr(form, name).remove(id=record.id)
        self.control.action_draft()
        with Form(self.control, view=view) as form:
            for name, record in fields.items():
                getattr(form, name).remove(id=record.id)
        for name in fields:
            self.assertFalse(self.control[name])

    def test_control_scope_spanish_labels(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        labels = {
            'it_inventory_ids': 'Sistemas de TI',
            'third_party_ids': 'Proveedores',
            'physical_location_ids': 'Ubicaciones Físicas',
            'business_process_ids': 'Procesos de negocio',
        }
        for lang in ('es_ES', 'es_MX'):
            model = self.env['control.design'].with_context(lang=lang)
            for name, expected in labels.items():
                self.assertEqual(model.fields_get([name])[name]['string'], expected)
            view = self.env.ref('grcbit_risk_management.control_design_form').with_context(lang=lang)
            arch = etree.fromstring(view.arch_db.encode())
            self.assertEqual(arch.xpath("//page[@name='control_scope']/@string"), ['Alcance del control'])

    def test_next_review_date_is_only_writable_in_review(self):
        date_value = date(2030, 1, 1)
        values = {
            'name': 'New control', 'description': 'Purpose',
            'responsible_id': self.control.responsible_id.id,
            'next_review_date': date_value,
        }
        with self.assertRaises(UserError), self.env.cr.savepoint():
            self.env['control.design'].create(values)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            self.env['control.design'].with_context(default_next_review_date=date_value).create({
                key: value for key, value in values.items() if key != 'next_review_date'
            })
        with self.assertRaises(UserError), self.env.cr.savepoint():
            self.control.next_review_date = date_value
        self.control.control_design_criteria_id = self.criteria
        self.control.action_design()
        with self.assertRaises(UserError), self.env.cr.savepoint():
            self.control.next_review_date = date_value
        self.control.action_implemented()
        self.control.next_review_date = date_value
        self.assertEqual(self.control.next_review_date, date_value)
        other = self.control.copy()
        with self.assertRaises(UserError), self.env.cr.savepoint():
            (self.control | other).write({'next_review_date': date_value})
        self.assertFalse(other.next_review_date)
        self.control.control_evaluation_criteria_id = self.evaluation
        self.control.with_user(self.approver).action_approved()
        self.assertFalse(self.control.copy().next_review_date)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            self.control.next_review_date = date_value
        self.control.action_obsolete()
        with self.assertRaises(UserError), self.env.cr.savepoint():
            self.control.next_review_date = date_value

    def test_activity_and_evidence_details(self):
        arch = etree.fromstring(self.env['control.design'].get_view(
            self.env.ref('grcbit_risk_management.control_design_form').id, 'form'
        )['arch'])
        self.assertEqual(len(arch.xpath("//page[@name='review_approval']//field[@name='estimated_date']")), 1)
        for field in ('activity_control_ids', 'control_evidence_ids'):
            section = arch.xpath("//field[@name='%s']" % field)[0]
            self.assertFalse(section.xpath(".//field[@name='control_design_id']"))
            self.assertTrue(section.xpath("./list/button[@name='action_view_details']"))
        for model, values, view_name in (
            ('activity.control', {'name': 'Activity', 'responsible_id': self.control.responsible_id.id}, 'control_activity_details_form'),
            ('control.evidence', {'name': 'Evidence'}, 'control_evidence_details_form'),
        ):
            record = self.env[model].create({**values, 'control_design_id': self.control.id}).with_user(self.user)
            action = record.action_view_details()
            self.assertEqual((action['res_model'], action['res_id'], action['target']), (model, record.id, 'new'))
            view = self.env.ref('grcbit_risk_management.' + view_name)
            self.assertEqual(action['views'], [(view.id, 'form')])
            self.assertNotEqual(etree.fromstring(view.arch_db.encode()).get('edit'), '0')
            if model == 'activity.control':
                with Form(record, view=view) as form:
                    form.name = 'Edited activity'
                self.assertEqual(record.name, 'Edited activity')
                self.control.control_design_criteria_id = self.criteria
                self.control.action_design()
                with Form(record, view=view) as form:
                    with self.assertRaises(AssertionError):
                        form.name = 'Locked activity'
            else:
                with Form(record, view=view) as form:
                    form.name = 'Edited evidence'
                self.assertEqual(record.name, 'Edited evidence')
                self.control.action_implemented()
                with Form(record, view=view) as form:
                    with self.assertRaises(AssertionError):
                        form.name = 'Locked evidence'
        self.assertNotIn('policy', self.env['activity.control']._fields)
        self.assertNotIn('policy_upload', self.env['activity.control']._fields)

    def test_multi_record_requires_all_evaluations(self):
        other = self.control.copy()
        self.control.control_design_criteria_id = self.criteria
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            (self.control | other).write({'state': 'in_progress'})
        self.assertEqual(self.control.state, 'design')
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.env['control.design'].with_context(default_state='in_progress').create({
                'name': 'Incomplete control', 'description': 'Purpose',
                'responsible_id': self.control.responsible_id.id,
            })

    def test_state_translations(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang in ('es_ES', 'es_MX'):
            states = dict(self.env['control.design'].with_context(lang=lang).fields_get(['state'])['state']['selection'])
            self.assertEqual(states['design'], 'Diseño')
            self.assertEqual(states['in_progress'], 'En curso')
