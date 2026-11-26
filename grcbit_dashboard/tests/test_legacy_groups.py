from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestLegacyGroupsRemoved(TransactionCase):
    def test_obsolete_groups_and_privileges_removed(self):
        names = {
            'grcbit_base': (
                'group_grc_consultant', 'group_guest', 'group_grc_admin',
                'privilege_grc_consultant', 'privilege_guest', 'privilege_grc_admin',
                'group_dashboard_viewer', 'privilege_dashboard_viewer',
            ),
            'grcbit_ai': ('group_ai_admin', 'privilege_ai_security', 'module_grcbit_ai'),
            'grcbit_risk_management': (
                'module_grcbit_risk_control',
                'group_control_draft', 'group_control_design',
                'group_control_implementation', 'group_control_approval',
                'group_control_reject', 'group_control_setdraft',
                'group_control_design_evaluation', 'group_control_effectiveness_evaluation',
                'privilege_control_draft', 'privilege_control_design',
                'privilege_control_implementation', 'privilege_control_approval',
                'privilege_control_reject', 'privilege_control_setdraft',
                'privilege_control_design_evaluation', 'privilege_control_effectiveness_evaluation',
            ),
        }
        for module, identifiers in names.items():
            for name in identifiers:
                self.assertFalse(self.env.ref(f'{module}.{name}', raise_if_not_found=False))

    def test_current_role_hierarchy_remains(self):
        for viewer, contributor in (
            ('grcbit_base.group_asset_management', 'grcbit_base.group_asset_contributor'),
            ('grcbit_base.group_risk_management', 'grcbit_base.group_risk_contributor'),
            ('grcbit_base.group_control', 'grcbit_base.group_control_contributor'),
            ('grcbit_base.group_isms', 'grcbit_base.group_isms_contributor'),
            ('grcbit_base.group_compliance', 'grcbit_base.group_compliance_contributor'),
        ):
            self.assertIn(self.env.ref(viewer), self.env.ref(contributor).implied_ids)
