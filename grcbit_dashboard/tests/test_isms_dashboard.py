from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase
from odoo.tests.common import new_test_user


class TestIsmsDashboard(TransactionCase):
    def setUp(self):
        super().setUp()
        if 'statement.applicability' not in self.env:
            self.skipTest('ISO 27001 is not installed')
        self.category, self.empty_category = self.env['control.category'].create([
            {'id_control_category': 'test-dashboard-1', 'name': 'Dashboard ISO category'},
            {'id_control_category': 'test-dashboard-2', 'name': 'Dashboard empty category'},
        ])
        original = self.env.ref('grcbit_iso27001.catalog_iso_control_001')
        self.controls = self.env['iso.control']
        for index in range(5):
            self.controls |= original.copy({
                'name': f'Dashboard ISO control {index}',
                'control_category_id': self.category.id,
                'active': index != 3,
            })
        self.statements = self.env['statement.applicability'].create([
            {'name': control.id, 'is_applicable': index != 2, 'active': index != 4, 'reason_selection': 'Test'}
            for index, control in enumerate(self.controls)
        ])
        owner = self.env.user
        self.design = self.env['control.design'].create({
            'name': 'ISMS dashboard design', 'description': 'Test',
            'responsible_id': owner.id,
            'iso_control_id': [Command.link(self.controls[0].id)],
            'control_design_criteria_id': self.env.ref('grcbit_risk_management.control_design_criteria_3').id,
            'control_evaluation_criteria_id': self.env.ref('grcbit_risk_management.control_evaluation_criteria_4').id,
        })

    def dashboard(self, **filters):
        return self.env['risk.factor'].get_executive_isms_dashboard(**filters)

    def test_category_averages_and_filters(self):
        data = self.dashboard(category_id=self.category.id)
        row = data['rows'][0]
        self.assertTrue(data['available'])
        self.assertEqual(row['total'], 2)
        self.assertEqual(sorted(row['statement_ids']), sorted(self.statements[:2].ids))
        self.assertEqual(
            [row[field] for field in ('control_status', 'control_coverage_percentage', 'iso_control_design', 'iso_control_effectiveness')],
            [12.5, 50, 30, 40],
        )
        self.assertEqual(len(data['options']), len(self.dashboard()['options']))
        empty = self.dashboard(category_id=self.empty_category.id)['rows'][0]
        self.assertEqual(empty['total'], 0)
        self.assertIsNone(empty['control_status'])
        self.design.active = False
        self.assertEqual(self.dashboard(category_id=self.category.id)['rows'][0]['control_coverage_percentage'], 0)
        self.empty_category.active = False
        with self.assertRaises(ValidationError):
            self.dashboard(category_id=self.empty_category.id)

    def test_isms_viewer_can_read_dashboard_data(self):
        user = new_test_user(
            self.env, login='isms_dashboard_viewer',
            groups='base.group_user,grcbit_base.group_isms',
        )
        row = self.env['risk.factor'].with_user(user).get_executive_isms_dashboard(
            category_id=self.category.id,
        )['rows'][0]
        self.assertEqual((row['total'], row['control_status'], row['control_coverage_percentage']), (2, 12.5, 50))

    def test_catalog_category_labels_are_translated_without_numbers(self):
        labels = {
            'en_US': ['Organizational controls', 'Personal controls', 'Physical controls', 'Technological controls'],
            'es_ES': ['Controles organizacionales', 'Controles de personas', 'Controles físicos', 'Controles tecnológicos'],
            'es_MX': ['Controles organizacionales', 'Controles de personas', 'Controles físicos', 'Controles tecnológicos'],
        }
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_iso27001')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        categories = [
            self.env.ref('grcbit_iso27001.' + xmlid)
            for xmlid in ('organizational_control', 'personal_control', 'physical_control', 'technological_control')
        ]
        for lang, expected in labels.items():
            data = self.env['risk.factor'].with_context(lang=lang).get_executive_isms_dashboard()
            options = {item['id']: item['name'] for item in data['options']}
            rows = {item['id']: item['name'] for item in data['rows']}
            self.assertEqual([options[category.id] for category in categories], expected)
            self.assertEqual([rows[category.id] for category in categories], expected)

    def test_respects_record_rules_for_statements_and_controls(self):
        user = new_test_user(self.env, login='isms_dashboard_guest', groups='base.group_user,grcbit_base.group_grc_auditor')
        group = self.env.ref('grcbit_base.group_grc_auditor')
        for model, domain in (
            ('statement.applicability', [('id', 'in', self.statements[:2].ids)]),
            ('iso.control', [('id', '=', self.controls[1].id)]),
        ):
            self.env['ir.rule'].create({
                'name': 'ISMS dashboard restriction ' + model,
                'model_id': self.env['ir.model']._get_id(model),
                'domain_force': repr(domain),
                'groups': [Command.link(group.id)],
            })
        row = self.env['risk.factor'].with_user(user).get_executive_isms_dashboard(
            category_id=self.category.id,
        )['rows'][0]
        self.assertEqual((row['total'], row['control_coverage_percentage']), (1, 0))

    def test_does_not_count_hidden_control_designs(self):
        user = new_test_user(
            self.env, login='isms_dashboard_hidden_design',
            groups='base.group_user,grcbit_base.group_grc_auditor',
        )
        self.env['ir.rule'].create({
            'name': 'Hide control design from dashboard',
            'model_id': self.env['ir.model']._get_id('control.design'),
            'domain_force': repr([('id', '!=', self.design.id)]),
            'groups': [Command.link(self.env.ref('grcbit_base.group_grc_auditor').id)],
        })
        row = self.env['risk.factor'].with_user(user).get_executive_isms_dashboard(
            category_id=self.category.id,
        )['rows'][0]
        self.assertEqual(row['control_coverage_percentage'], 0)
        self.assertEqual(row['control_status'], 0)

    def test_multiple_categories_and_statement_changes(self):
        other = self.controls[0].copy({
            'name': 'ISO control in another category',
            'control_category_id': self.empty_category.id,
        })
        statement = self.env['statement.applicability'].create({
            'name': other.id, 'is_applicable': True, 'reason_selection': 'Test',
        })
        self.design.iso_control_id = [Command.link(other.id)]
        rows = {row['id']: row for row in self.dashboard()['rows']}
        self.assertEqual((rows[self.category.id]['total'], rows[self.category.id]['control_status']), (2, 12.5))
        self.assertEqual((rows[self.empty_category.id]['total'], rows[self.empty_category.id]['control_status']), (1, 25))
        statement.is_applicable = False
        row = self.dashboard(category_id=self.empty_category.id)['rows'][0]
        self.assertEqual(row['total'], 0)
        self.assertIsNone(row['iso_control_effectiveness'])
