from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase
from odoo.tests.common import new_test_user


class TestComplianceDashboard(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.version, cls.empty, cls.not_applicable, cls.archived = cls.env['compliance.version'].create([
            {'name': 'Dashboard compliance', 'is_applicable': True},
            {'name': 'Dashboard empty', 'is_applicable': True},
            {'name': 'Dashboard not applicable'},
            {'name': 'Dashboard archived', 'is_applicable': True, 'active': False},
        ])
        objective, archived_objective = cls.env['compliance.control.objective'].create([
            {'name': 'Dashboard objective', 'compliance_version_id': cls.version.id},
            {'name': 'Dashboard archived objective', 'compliance_version_id': cls.version.id, 'active': False},
        ])
        cls.requirements = cls.env['compliance.control'].create([
            {'name': f'Dashboard requirement {i}', 'compliance_control_objective_id': objective.id}
            for i in range(5)
        ])
        cls.env['compliance.control'].create([
            {'name': 'Dashboard archived requirement', 'compliance_control_objective_id': objective.id, 'active': False},
            {'name': 'Dashboard requirement under archived objective', 'compliance_control_objective_id': archived_objective.id},
        ])
        employee = cls.env.user
        catalogs = {
            'control_type_id': 'control.type',
            'security_property_id': 'security.property',
            'cybersecurity_concept_id': 'cybersecurity.concept',
            'operational_capability_id': 'operational.capability',
            'security_domain_id': 'security.domain',
        }
        values = {
            'description': 'Dashboard control',
            'responsible_id': employee.id,
            'control_design_criteria_id': cls.env.ref('grcbit_risk_management.control_design_criteria_1').id,
            'control_evaluation_criteria_id': cls.env.ref('grcbit_risk_management.control_evaluation_criteria_1').id,
            **{
                field: [Command.link(cls.env[model].create({
                    'name': 'Dashboard compliance test', 'description': 'Test',
                }).id)]
                for field, model in catalogs.items()
            },
        }
        cls.controls = cls.env['control.design'].create([
            dict(values, name=f'Dashboard control {state}', state=state,
                 compliance_control_ids=[Command.link(requirement.id)])
            for state, requirement in zip(
                ('design', 'in_progress', 'implemented', 'approved'), cls.requirements
            )
        ])

    def dashboard(self, **filters):
        return self.env['compliance.version'].get_executive_compliance_dashboard(**filters)

    def test_weighted_score_and_duplicate_control(self):
        row = self.dashboard(version_id=self.version.id)['rows'][0]
        self.assertEqual((row['percentage'], row['covered'], row['total']), (20, 1, 5))
        self.assertEqual(sorted(row['pending_ids']), sorted((self.requirements - self.requirements[3]).ids))
        self.assertEqual(
            [(item['name'], item['covered'], item['total']) for item in row['objectives']],
            [('Dashboard objective', 1, 5)],
        )
        self.controls[3].write({'compliance_control_ids': [Command.link(self.requirements[0].id)]})
        row = self.dashboard(version_id=self.version.id)['rows'][0]
        self.assertEqual((row['percentage'], row['covered'], row['total']), (40, 2, 5))
        self.controls[3].active = False
        row = self.env['compliance.version'].with_context(active_test=False).get_executive_compliance_dashboard(
            version_id=self.version.id,
        )['rows'][0]
        self.assertEqual((row['percentage'], row['covered'], row['total']), (0, 0, 5))

    def test_compliance_viewer_can_read_dashboard_data(self):
        user = new_test_user(
            self.env, login='compliance_dashboard_viewer',
            groups='base.group_user,grcbit_base.group_compliance',
        )
        row = self.env['compliance.version'].with_user(user).get_executive_compliance_dashboard(
            version_id=self.version.id,
        )['rows'][0]
        self.assertEqual((row['percentage'], row['covered'], row['total']), (20, 1, 5))

    def test_filters_and_empty_versions(self):
        data = self.dashboard()
        ids = {option['id'] for option in data['options']}
        self.assertIn(self.version.id, ids)
        self.assertIn(self.empty.id, ids)
        self.assertNotIn(self.not_applicable.id, ids)
        self.assertNotIn(self.archived.id, ids)
        self.assertIsNone(self.dashboard(version_id=self.empty.id)['rows'][0]['percentage'])
        self.assertEqual(self.dashboard(version_id=self.version.id, progress='low')['rows'][0]['percentage'], 20)
        self.assertFalse(self.dashboard(version_id=self.version.id, progress='medium')['rows'])
        self.assertEqual(self.dashboard(version_id=self.empty.id, progress='empty')['rows'][0]['id'], self.empty.id)
        self.controls.write({'state': 'approved'})
        self.assertEqual(self.dashboard(version_id=self.version.id, progress='high')['rows'][0]['percentage'], 80)
        self.controls[0].write({'compliance_control_ids': [Command.link(self.requirements[4].id)]})
        self.assertEqual(self.dashboard(version_id=self.version.id, progress='complete')['rows'][0]['percentage'], 100)
        self.assertFalse(self.dashboard(version_id=self.version.id, progress='high')['rows'])
        for filters in ({'version_id': self.not_applicable.id}, {'progress': 'invalid'}):
            with self.assertRaises(ValidationError):
                self.dashboard(**filters)

    def test_dashboard_respects_record_rules(self):
        user = new_test_user(
            self.env, login='compliance_dashboard_guest',
            groups='base.group_user,grcbit_base.group_grc_auditor',
        )
        self.env['ir.rule'].create({
            'name': 'Dashboard visible controls',
            'model_id': self.env['ir.model']._get_id('control.design'),
            'domain_force': repr([('id', '=', self.controls[3].id)]),
            'groups': [Command.link(self.env.ref('grcbit_base.group_grc_auditor').id)],
        })
        row = self.env['compliance.version'].with_user(user).get_executive_compliance_dashboard(
            version_id=self.version.id,
        )['rows'][0]
        self.assertEqual((row['percentage'], row['covered'], row['total']), (20, 1, 5))
