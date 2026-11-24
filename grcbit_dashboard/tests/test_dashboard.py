from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase
from odoo.tests.common import new_test_user
from odoo.tools.translate import PoFileReader


class TestRiskDashboard(TransactionCase):
    def test_upgrade_clears_only_missing_root_client_action(self):
        path = Path(__file__).resolve().parents[1] / 'migrations' / '19.0.1.2.2' / 'pre-migration.py'
        spec = spec_from_file_location('dashboard_menu_migration', path)
        migration = module_from_spec(spec)
        spec.loader.exec_module(migration)
        menu = self.env.ref('grcbit_base.menu_root')
        action = self.env.ref('grcbit_dashboard.action_executive_dashboard')
        self.env.cr.execute("UPDATE ir_ui_menu SET action = %s WHERE id = %s",
                            (f'ir.actions.client,{action.id}', menu.id))
        migration.migrate(self.env.cr, '19.0.1.2.1')
        self.env.cr.execute("SELECT action FROM ir_ui_menu WHERE id = %s", (menu.id,))
        self.assertEqual(self.env.cr.fetchone()[0], f'ir.actions.client,{action.id}')

        self.env.cr.execute("UPDATE ir_ui_menu SET action = %s WHERE id = %s",
                            ('ir.actions.client,-1', menu.id))
        migration.migrate(self.env.cr, '19.0.1.2.1')
        self.env.cr.execute("SELECT action FROM ir_ui_menu WHERE id = %s", (menu.id,))
        self.assertIsNone(self.env.cr.fetchone()[0])

    def test_spanish_translation_file_is_readable_by_odoo(self):
        path = Path(__file__).resolve().parents[1] / 'i18n' / 'es.po'
        rows = list(PoFileReader(str(path)))
        self.assertTrue(any(
            row['type'] == 'code'
            and row['src'] == 'Risk heat map'
            and row['value'] == 'Mapa de calor de riesgos'
            for row in rows
        ))
        self.assertTrue(any(
            row['type'] == 'model' and row['imd_name'] == 'menu_executive_dashboard'
            and row['value'] == 'Tablero ejecutivo'
            for row in rows
        ))

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not cls.env.user.employee_id:
            cls.env['hr.employee'].create({'name': 'Dashboard reviewer', 'user_id': cls.env.uid})
        cls.classification = cls.env['risk.classification'].create({
            'name': 'Dashboard category', 'description': 'Test',
        })
        cls.company_risk = cls.env['company.risk'].create({
            'risk_name': 'Dashboard strategic risk',
            'risk_classification': [Command.link(cls.classification.id)],
        })
        owner = cls.env['hr.employee'].create({'name': 'Dashboard risk owner'})
        values = {
            'consequence': 'Test',
            'responsible': owner.id,
            'quantification': 1,
            'impact_level_id': cls.env.ref('grcbit_risk_management.impact_level_5').id,
            'probability_level_id': cls.env.ref('grcbit_risk_management.probability_level_5').id,
        }
        cls.risks = cls.env['risk.factor'].create([
            dict(values, name='Dashboard IT', risk_assessment_type='it_system',
                 company_risk_ids=[Command.link(cls.company_risk.id)]),
            dict(values, name='Dashboard process', risk_assessment_type='process',
                 risk_factor_company_risk_ids=[Command.create({'company_risk_id': cls.company_risk.id})]),
            dict(values, name='Dashboard archived', risk_assessment_type='vendor',
                 company_risk_ids=[Command.link(cls.company_risk.id)]),
        ])
        cls.risks[0].write({'residual_risk': 'Medium'})
        cls.risks[1].write({'residual_risk': False})
        cls.risks[:2].write({'state': 'approved'})
        cls.risks[2].write({'active': False})

    def test_counts_and_unassessed_residual(self):
        data = self.env['risk.factor'].get_executive_risk_dashboard(
            classification_id=self.classification.id,
        )
        self.assertEqual(data['total'], 2)
        critical = self.env.ref('grcbit_risk_management.risk_level_5').id
        medium = self.env.ref('grcbit_risk_management.risk_level_2').id
        counts = {(row['inherent_id'], row['residual_id']): row['count'] for row in data['counts']}
        self.assertEqual(counts[(critical, medium)], 1)
        self.assertEqual(counts[(critical, False)], 1)

    def test_draft_and_review_risks_are_excluded(self):
        self.risks[1].write({'state': 'review'})
        self.assertEqual(self.env['risk.factor'].get_executive_risk_dashboard(
            classification_id=self.classification.id,
        )['total'], 1)

    def test_combined_filters_and_invalid_filter(self):
        dashboard = self.env['risk.factor'].get_executive_risk_dashboard
        data = dashboard(classification_id=self.classification.id,
                         assessment_type='process', company_risk_id=self.company_risk.id)
        self.assertEqual(data['total'], 1)
        self.assertEqual(dashboard(company_risk_id=self.company_risk.id, assessment_type='vendor')['total'], 0)
        with self.assertRaises(ValidationError):
            dashboard(assessment_type='invalid')

    def test_archived_risks_excluded_even_with_active_test_disabled(self):
        dashboard = self.env['risk.factor'].with_context(active_test=False).get_executive_risk_dashboard
        self.assertEqual(dashboard(company_risk_id=self.company_risk.id, assessment_type='vendor')['total'], 0)

    def test_record_rules_limit_dashboard_counts(self):
        user = new_test_user(
            self.env, login='dashboard_guest',
            groups='base.group_user,grcbit_base.group_guest',
        )
        self.env['ir.rule'].create({
            'name': 'Dashboard test risk restriction',
            'model_id': self.env['ir.model']._get_id('risk.factor'),
            'domain_force': repr([('id', '=', self.risks[0].id)]),
            'groups': [Command.link(self.env.ref('grcbit_base.group_guest').id)],
        })
        data = self.env['risk.factor'].with_user(user).get_executive_risk_dashboard(
            company_risk_id=self.company_risk.id,
        )
        self.assertEqual(data['total'], 1)
