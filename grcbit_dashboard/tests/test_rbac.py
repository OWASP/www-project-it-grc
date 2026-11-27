from lxml import etree

from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged


class TestDashboardSectionAccess(TransactionCase):
    def test_module_roles_control_menu_and_rpc_sections(self):
        sections = {
            'risk': ('risk.factor', 'get_executive_risk_dashboard'),
            'compliance': ('compliance.version', 'get_executive_compliance_dashboard'),
            'isms': ('risk.factor', 'get_executive_isms_dashboard'),
        }
        cases = (
            ('risk', 'grcbit_base.group_risk_management', {'risk'}),
            ('risk_manager', 'grcbit_base.group_risk_manager', {'risk'}),
            ('compliance', 'grcbit_base.group_compliance', {'compliance'}),
            ('compliance_contributor', 'grcbit_base.group_compliance_contributor', {'compliance'}),
            ('isms', 'grcbit_base.group_isms', {'isms'}),
            ('isms_manager', 'grcbit_base.group_isms_manager', {'isms'}),
            ('combined', 'grcbit_base.group_risk_management,grcbit_base.group_isms', {'risk', 'isms'}),
            ('auditor', 'grcbit_base.group_grc_auditor', set(sections)),
            ('asset', 'grcbit_base.group_asset_management', set()),
            ('control', 'grcbit_base.group_control', set()),
            ('unassigned', '', set()),
        )
        menu = self.env.ref('grcbit_dashboard.menu_executive_dashboard').id
        for label, groups, allowed in cases:
            user = new_test_user(
                self.env, login='dashboard_access_' + label,
                groups=','.join(filter(None, ('base.group_user', groups))),
            )
            with self.subTest(role=label):
                visible = self.env['ir.ui.menu'].with_user(user)._visible_menu_ids()
                self.assertEqual(menu in visible, bool(allowed))
                for section, (model, method) in sections.items():
                    dashboard = getattr(self.env[model].with_user(user), method)
                    if section in allowed:
                        self.assertIsInstance(dashboard(), dict)
                    else:
                        with self.assertRaises(AccessError), self.env.cr.savepoint():
                            dashboard()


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
        cls.unassigned = new_test_user(cls.env, login='rbac_unassigned', groups='base.group_user')
        cls.vendor = cls.env['third.party'].create({'name': 'RBAC vendor', 'description': 'Test'})

    def test_asset_roles_and_unassigned_access(self):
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
            self.vendor.with_user(self.unassigned).read(['name'])

    def test_catalog_access_requires_grc_role_even_for_system_users(self):
        system = new_test_user(
            self.env, login='rbac_system_without_grc',
            groups='base.group_user,base.group_system',
        )
        auditor = new_test_user(
            self.env, login='rbac_catalog_auditor',
            groups='base.group_user,grcbit_base.group_grc_auditor',
        )
        managers = {
            role: new_test_user(
                self.env, login='rbac_catalog_' + role,
                groups='base.group_user,base.group_system,grcbit_base.group_' + role,
            )
            for role in ('risk_manager', 'control_manager', 'isms_manager', 'isms_contributor')
        }
        cases = (
            ('impact.level', 'risk_manager', 'grcbit_risk_management.menu_impact_level'),
            ('probability.level', 'risk_manager', 'grcbit_risk_management.menu_probability_level'),
            ('risk.level', 'risk_manager', 'grcbit_risk_management.menu_risk_level'),
            ('inherent.risk.level', 'risk_manager', 'grcbit_risk_management.menu_inherent_risk_level'),
            ('residual.risk.level', 'risk_manager', 'grcbit_risk_management.menu_residual_risk_level'),
            ('control.design.criteria', 'control_manager', 'grcbit_risk_management.menu_control_design_criteria'),
            ('control.evaluation.criteria', 'control_manager', 'grcbit_risk_management.menu_control_evaluation_criteria'),
            ('statement.applicability', 'isms_contributor', 'grcbit_iso27001.menu_statement_applicability'),
            ('control.category', 'isms_manager', 'grcbit_iso27001.menu_control_category'),
            ('iso.control', 'isms_manager', 'grcbit_iso27001.menu_iso_control'),
        )
        for model, role, menu in cases:
            with self.subTest(model=model):
                for user in (self.unassigned, system):
                    records = self.env[model].with_user(user)
                    for operation in ('read', 'write', 'create', 'unlink'):
                        self.assertFalse(records.has_access(operation), (user.login, model, operation))
                    with self.assertRaises(AccessError), self.env.cr.savepoint():
                        records.search([], limit=1)
                    self.assertNotIn(
                        self.env.ref(menu).id,
                        self.env['ir.ui.menu'].with_user(user)._visible_menu_ids(),
                    )
                for operation in ('read', 'write', 'create'):
                    self.assertTrue(self.env[model].with_user(managers[role]).has_access(operation))
                self.assertFalse(self.env[model].with_user(managers[role]).has_access('unlink'))
                self.assertTrue(self.env[model].with_user(auditor).has_access('read'))
                self.assertFalse(self.env[model].with_user(auditor).has_access('write'))

    def test_control_approval_requires_separate_user(self):
        maker = new_test_user(
            self.env, login='rbac_control_maker',
            groups='base.group_user,grcbit_base.group_control_contributor,grcbit_base.group_control_approver',
        )
        reviewer = new_test_user(
            self.env, login='rbac_control_reviewer',
            groups='base.group_user,grcbit_base.group_control_approver',
        )
        employee = maker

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
            'responsible_id': self.env.user.id,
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

    def test_ai_company_isolation_and_manager(self):
        if 'ai.system' not in self.env:
            self.skipTest('AI module is not installed')
        user = new_test_user(self.env, login='rbac_ai_contributor',
                             groups='base.group_user,grcbit_ai.group_ai_contributor')
        manager = new_test_user(self.env, login='rbac_ai_manager',
                                groups='base.group_user,grcbit_ai.group_ai_manager')
        other_company = self.env['res.company'].create({'name': 'RBAC other company'})
        system = self.env['ai.system'].create({'name': 'Restricted system', 'company_id': other_company.id})
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            system.with_user(user).read(['name'])
        self.assertFalse(self.env['mcp.security.rule'].with_user(user).has_access('write'))
        self.assertTrue(self.env['mcp.security.rule'].with_user(manager).has_access('write'))
        self.assertTrue(self.env['ai.system'].with_user(manager).has_access('write'))

    def test_approval_batch_cannot_replace_existing_submitter(self):
        maker = new_test_user(self.env, login='rbac_batch_maker',
                              groups='base.group_user,grcbit_base.group_control_contributor')
        employee = maker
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
        employee = user
        risk = self.env['risk.factor'].create({
            'name': 'Reset risk', 'consequence': 'Test', 'responsible': employee.id,
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'quantification': 1,
        })
        risk.sudo().write({'state': 'approved'})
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
        employee = user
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


@tagged('post_install', '-at_install')
class TestAuditorAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.auditor = new_test_user(
            cls.env, login='rbac_auditor',
            groups='base.group_user,grcbit_base.group_grc_auditor',
        )

    def test_all_grc_models_are_read_only(self):
        modules = ['grcbit_base', 'grcbit_risk_management', 'grcbit_iso27001',
                   'grcbit_compliance', 'grcbit_ai', 'grcbit_dashboard']
        data = self.env['ir.model.data'].search([
            ('module', 'in', modules), ('model', '=', 'ir.model'),
            ('name', '=like', 'model_%'),
        ])
        for model in self.env['ir.model'].browse(data.mapped('res_id')):
            if model.model not in self.env or self.env[model.model]._abstract:
                continue
            with self.subTest(model=model.model):
                recordset = self.env[model.model].with_user(self.auditor)
                self.assertTrue(recordset.has_access('read'), model.model)
                for operation in ('write', 'create', 'unlink'):
                    self.assertFalse(recordset.has_access(operation), f'{model.model}: {operation}')
                recordset.search([], limit=1).read(['display_name'])

    def test_roles_share_grc4ciso_category(self):
        category = self.env.ref('grcbit_base.module_grcbit_base')
        self.assertEqual(category.name, 'GRC4CISO')
        privileges = [
            'grcbit_base.privilege_asset_management', 'grcbit_base.privilege_risk_management',
            'grcbit_base.privilege_control', 'grcbit_base.privilege_isms',
            'grcbit_base.privilege_compliance', 'grcbit_base.privilege_grc_auditor',
            'grcbit_base.privilege_risk_register_approver',
            'grcbit_base.privilege_organizational_context_approver',
            'grcbit_base.privilege_control_approver',
        ]
        if self.env.ref('grcbit_ai.privilege_grcbit_ai', raise_if_not_found=False):
            privileges.append('grcbit_ai.privilege_grcbit_ai')
        for xmlid in privileges:
            self.assertEqual(self.env.ref(xmlid).category_id, category)
        hierarchy = self.env['res.groups']._get_view_group_hierarchy()
        entry = next(item for item in hierarchy['categories'] if item['id'] == category.id)
        self.assertEqual(entry['name'], 'GRC4CISO')
        self.assertEqual(set(entry['privilege_ids']), {self.env.ref(p).id for p in privileges})
        view = self.env.ref('base.view_users_form')
        self.assertIn('res_user_group_ids', view.arch_db)

    def test_dashboard_and_security_rules_visible(self):
        menus = ['grcbit_dashboard.menu_executive_dashboard']
        if self.env.ref('grcbit_ai.mcp_security_rule_menu', raise_if_not_found=False):
            menus.append('grcbit_ai.mcp_security_rule_menu')
        visible = self.env['ir.ui.menu'].with_user(self.auditor)._visible_menu_ids()
        for xmlid in menus:
            self.assertIn(self.env.ref(xmlid).id, visible)

    def test_ai_manager_and_viewer_security_rules(self):
        if 'mcp.security.rule' not in self.env:
            self.skipTest('AI module is not installed')
        manager = new_test_user(
            self.env, login='rbac_security_manager',
            groups='base.group_user,grcbit_ai.group_ai_manager',
        )
        viewer = new_test_user(
            self.env, login='rbac_security_viewer',
            groups='base.group_user,grcbit_ai.group_ai',
        )
        menu = self.env.ref('grcbit_ai.mcp_security_rule_menu').id
        self.assertIn(menu, self.env['ir.ui.menu'].with_user(manager)._visible_menu_ids())
        self.assertNotIn(menu, self.env['ir.ui.menu'].with_user(viewer)._visible_menu_ids())
        for operation in ('read', 'write', 'create', 'unlink'):
            self.assertTrue(self.env['mcp.security.rule'].with_user(manager).has_access(operation))
        self.assertFalse(self.env['mcp.security.rule'].with_user(viewer).has_access('write'))

    def test_category_name_in_spanish(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
            self.env['ir.module.module']._get('grcbit_base')._update_translations([lang], overwrite=True)
            self.assertEqual(self.env.ref('grcbit_base.module_grcbit_base').with_context(lang=lang).name,
                             'GRC4CISO')

    def test_write_buttons_hidden_for_auditor(self):
        cases = [
            ('common.vulnerability.exposure', 'grcbit_risk_management.cve_form', 'search_cve'),
            ('risk.factor', 'grcbit_risk_management.risk_factor_form',
             '%(grcbit_risk_management.cvss_calculator_action)d'),
        ]
        if 'mcp.server' in self.env:
            cases.append(('mcp.server', 'grcbit_ai.mcp_server_view_form', 'action_scan_mcp_server'))
        for model, xmlid, action in cases:
            with self.subTest(model=model):
                view = self.env[model].with_user(self.auditor).get_view(self.env.ref(xmlid).id, 'form')
                arch = etree.fromstring(view['arch'])
                if model == 'risk.factor':
                    self.assertFalse(arch.xpath("//button[@string='CVSS Calculator']"))
                else:
                    self.assertFalse(arch.xpath("//button[@name=$name]", name=action))

    def test_ai_company_isolation(self):
        if 'ai.system' not in self.env:
            self.skipTest('AI module is not installed')
        other_company = self.env['res.company'].create({'name': 'Auditor other company'})
        system = self.env['ai.system'].create({'name': 'Restricted AI', 'company_id': other_company.id})
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            system.with_user(self.auditor).read(['name'])
        self.assertTrue(self.env['mcp.security.rule'].with_user(self.auditor).has_access('read'))
        self.assertFalse(self.env['mcp.security.rule'].with_user(self.auditor).has_access('write'))
