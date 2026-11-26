from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user


class TestModuleRoles(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.viewer = new_test_user(
            cls.env, login='rbac_asset_viewer',
            groups='base.group_user,grcbit_base.group_asset_management',
        )
        cls.contributor = new_test_user(
            cls.env, login='rbac_asset_contributor',
            groups='base.group_user,grcbit_base.group_asset_contributor',
        )
        cls.manager = new_test_user(
            cls.env, login='rbac_asset_manager',
            groups='base.group_user,grcbit_base.group_asset_manager',
        )
        cls.legacy = new_test_user(
            cls.env, login='rbac_legacy_consultant',
            groups='base.group_user,grcbit_base.group_grc_consultant',
        )
        cls.vendor = cls.env['third.party'].create({'name': 'RBAC vendor', 'description': 'Test'})

    def test_asset_roles_and_legacy_access(self):
        self.assertEqual(self.vendor.with_user(self.viewer).name, 'RBAC vendor')
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            self.vendor.with_user(self.viewer).write({'description': 'Denied'})
        self.vendor.with_user(self.contributor).write({'description': 'Allowed'})
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            self.vendor.with_user(self.contributor).unlink()
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            self.env['it.environment'].with_user(self.contributor).create({'name': 'Denied catalog'})
        self.env['it.environment'].with_user(self.manager).create({'name': 'Allowed catalog'})
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            self.vendor.with_user(self.legacy).read(['name'])

    def test_control_approval_requires_separate_user(self):
        maker = new_test_user(
            self.env, login='rbac_control_maker',
            groups='base.group_user,grcbit_base.group_control_contributor,grcbit_base.group_control_approver',
        )
        reviewer = new_test_user(
            self.env, login='rbac_control_reviewer',
            groups='base.group_user,grcbit_base.group_control_approver',
        )
        employee = self.env['hr.employee'].create({'name': 'Control maker', 'user_id': maker.id})
        self.env['hr.employee'].create({'name': 'Control reviewer', 'user_id': reviewer.id})
        control = self.env['control.design'].with_user(maker).create({
            'name': 'RBAC control', 'description': 'Test', 'responsible_id': employee.id,
            'control_design_criteria_id': self.env.ref('grcbit_risk_management.control_design_criteria_1').id,
        })
        control.action_design()
        control.action_implemented()
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            control.write({'state': 'approved'})
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            control.write({'submitted_by_user_id': reviewer.id})
        other = control.with_user(reviewer)
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            other.write({'name': 'Unauthorized edit'})
        other.write({'control_evaluation_criteria_id': self.env.ref(
            'grcbit_risk_management.control_evaluation_criteria_1').id})
        other.action_approved()
        self.assertEqual(other.state, 'approved')

    def test_viewer_cannot_invoke_submit_with_sudo(self):
        control = self.env['control.design'].create({
            'name': 'RBAC readonly control', 'description': 'Test',
            'responsible_id': self.env['hr.employee'].create({'name': 'Owner'}).id,
        })
        viewer = new_test_user(
            self.env, login='rbac_control_viewer',
            groups='base.group_user,grcbit_base.group_control',
        )
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            control.with_user(viewer).action_implemented()

    def test_domain_grants(self):
        cases = [
            ('risk', 'grcbit_base.group_risk_management', 'grcbit_base.group_risk_contributor', 'risk.factor'),
            ('control', 'grcbit_base.group_control', 'grcbit_base.group_control_contributor', 'control.design'),
            ('isms', 'grcbit_base.group_isms', 'grcbit_base.group_isms_contributor', 'isms.kpi'),
            ('compliance', 'grcbit_base.group_compliance', 'grcbit_base.group_compliance_contributor', 'compliance.version'),
            ('ai', 'grcbit_ai.group_ai', 'grcbit_ai.group_ai_contributor', 'ai.system'),
        ]
        if 'ai.system' not in self.env:
            cases.pop()
        for name, viewer_group, contributor_group, model in cases:
            viewer = new_test_user(self.env, login='rbac_%s_viewer' % name, groups='base.group_user,' + viewer_group)
            contributor = new_test_user(self.env, login='rbac_%s_contributor' % name, groups='base.group_user,' + contributor_group)
            self.assertTrue(self.env[model].with_user(viewer).has_access('read'))
            self.assertFalse(self.env[model].with_user(viewer).has_access('write'))
            self.assertTrue(self.env[model].with_user(contributor).has_access('write'))
            self.assertFalse(self.env[model].with_user(contributor).has_access('unlink'))

    def test_ai_company_isolation_and_security_admin(self):
        if 'ai.system' not in self.env:
            self.skipTest('AI module is not installed')
        user = new_test_user(self.env, login='rbac_ai_contributor',
                             groups='base.group_user,grcbit_ai.group_ai_contributor')
        security_admin = new_test_user(self.env, login='rbac_ai_security',
                                       groups='base.group_user,grcbit_ai.group_ai_admin')
        other_company = self.env['res.company'].create({'name': 'RBAC other company'})
        system = self.env['ai.system'].create({'name': 'Restricted system', 'company_id': other_company.id})
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            system.with_user(user).read(['name'])
        self.assertFalse(self.env['mcp.security.rule'].with_user(user).has_access('write'))
        self.assertTrue(self.env['mcp.security.rule'].with_user(security_admin).has_access('write'))
        self.assertFalse(self.env['ai.system'].with_user(security_admin).has_access('write'))

    def test_approval_batch_cannot_replace_existing_submitter(self):
        maker = new_test_user(self.env, login='rbac_batch_maker',
                              groups='base.group_user,grcbit_base.group_control_contributor')
        employee = self.env['hr.employee'].create({'name': 'Batch maker', 'user_id': maker.id})
        criteria = self.env.ref('grcbit_risk_management.control_design_criteria_1')
        controls = self.env['control.design'].with_user(maker).create([
            {'name': name, 'description': 'Test', 'responsible_id': employee.id,
             'control_design_criteria_id': criteria.id}
            for name in ('First batch control', 'Second batch control')
        ])
        controls.action_design()
        controls[0].action_implemented()
        with self.assertRaises(UserError), self.env.cr.savepoint():
            controls.write({'state': 'implemented'})
        self.assertEqual(controls[0].submitted_by_user_id, maker)

    def test_resetting_risk_does_not_bypass_control_permissions(self):
        user = new_test_user(
            self.env, login='rbac_risk_reset',
            groups='base.group_user,grcbit_base.group_risk_contributor',
        )
        employee = self.env['hr.employee'].create({'name': 'Risk owner', 'user_id': user.id})
        risk = self.env['risk.factor'].create({
            'name': 'Reset risk', 'consequence': 'Test', 'responsible': employee.id,
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'quantification': 1,
        })
        risk.with_user(user).write({'state': 'approved'})
        control = self.env['control.design'].create({
            'name': 'Linked control', 'description': 'Test', 'responsible_id': employee.id,
            'risk_factor_id': [(4, risk.id)],
        })
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            risk.with_user(user).action_reset_draft()
        self.assertEqual(risk.state, 'approved')
        self.assertEqual(control.state, 'design')

    def test_control_contributor_can_link_and_update_risk(self):
        user = new_test_user(
            self.env, login='rbac_control_link',
            groups='base.group_user,grcbit_base.group_control_contributor',
        )
        employee = self.env['hr.employee'].create({'name': 'Control owner', 'user_id': user.id})
        risk = self.env['risk.factor'].create({
            'name': 'Linked risk', 'consequence': 'Test', 'responsible': employee.id,
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'quantification': 1,
        })
        control = self.env['control.design'].with_user(user).create({
            'name': 'Linked control', 'description': 'Test', 'responsible_id': employee.id,
            'risk_factor_id': [(4, risk.id)],
            'control_design_criteria_id': self.env.ref('grcbit_risk_management.control_design_criteria_1').id,
        })
        control.action_design()
        control.action_implemented()
        self.assertEqual(control.state, 'implemented')
        self.assertFalse(self.env['risk.factor'].with_user(user).has_access('write'))
