from datetime import date

from lxml import etree

from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase, new_test_user


class TestControlWorkflow(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(
            cls.env, login='control_workflow_manager',
            groups='base.group_user,grcbit_base.group_grc_admin',
        )
        employee = cls.env['hr.employee'].create({'name': 'Reviewer', 'user_id': cls.user.id})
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
            self.control.action_approved()
        self.control.control_evaluation_criteria_id = self.evaluation
        self.control.action_approved()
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
            with self.assertRaises(AssertionError):
                form.estimated_date = date(2030, 1, 2)
            with self.assertRaises(AssertionError):
                form.name = 'Locked'
        self.control.action_approved()
        with Form(self.control, view=view) as form:
            with self.assertRaises(AssertionError):
                form.control_evaluation_criteria_id = self.evaluation
            with self.assertRaises(AssertionError):
                form.name = 'Locked'
        self.control.action_obsolete()
        with Form(self.control, view=view) as form:
            with self.assertRaises(AssertionError):
                form.name = 'Locked'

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
