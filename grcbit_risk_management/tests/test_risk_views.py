from ast import literal_eval

from lxml import etree

from odoo.tests import TransactionCase


class TestRiskViews(TransactionCase):
    def test_risk_level_styles_are_in_web_client_bundle(self):
        assets = self.env['ir.asset']
        paths = assets._get_asset_paths('web.assets_web', assets._get_asset_params())
        self.assertIn(
            '/grcbit_risk_management/static/src/css/control_style.css',
            [path for path, _full_path, _bundle, _modified in paths],
        )

    def test_level_badges_use_green_to_red_palette(self):
        palette = {
            'decoration-success': 1,
            'decoration-primary': 2,
            'decoration-info': 3,
            'decoration-warning': 4,
            'decoration-danger': 5,
        }
        for view_id in (
            'risk_factor_view', 'risk_factor_form', 'probability_level_view',
            'impact_level_view', 'risk_level_view', 'inherent_risk_level_view',
            'residual_risk_level_view',
        ):
            view = self.env.ref(f'grcbit_risk_management.{view_id}')
            arch = etree.fromstring(view.arch_db.encode())
            badges = arch.xpath(".//field[@widget='badge'][@decoration-success]")
            with self.subTest(view=view_id):
                self.assertTrue(badges)
                for badge in badges:
                    self.assertIn('risk_level_badge', badge.get('class', '').split())
                    for decoration, level in palette.items():
                        self.assertRegex(badge.get(decoration, ''), rf'==\s*{level}$')

    def test_level_kanbans_use_value_based_colors(self):
        for view_id, value_field in (
            ('risk_factor_kanban', 'inherent_risk_value'),
            ('probability_level_kanban', 'value'),
            ('impact_level_kanban', 'value'),
            ('risk_level_kanban', 'value'),
            ('inherent_risk_level_kanban', 'risk_level_value'),
            ('residual_risk_level_kanban', 'residual_risk_level_value'),
        ):
            view = self.env.ref(f'grcbit_risk_management.{view_id}')
            arch = etree.fromstring(view.arch_db.encode())
            with self.subTest(view=view_id):
                self.assertTrue(arch.xpath(f".//field[@name='{value_field}']"))
                self.assertTrue(arch.xpath(".//div[starts-with(@t-attf-class, 'risk_level_color_')]"))

    def test_catalog_actions_use_list_and_form(self):
        action_ids = (
            'risk_factor_action', 'risk_factor_dash', 'risk_factor_dash_residual',
            'probability_level_action', 'impact_level_action', 'impact_category_action',
            'risk_level_action', 'risk_classification_action', 'inherent_risk_level_action',
            'residual_risk_level_action', 'company_objective_action', 'company_risk_action',
            'control_design_action', 'control_design_criteria_action',
            'control_evaluation_criteria_action',
        )
        for action_id in action_ids:
            with self.subTest(action=action_id):
                action = self.env.ref(f'grcbit_risk_management.{action_id}')
                self.assertEqual(action.view_mode, 'list,form')
                self.assertEqual([view_type for _, view_type in action.views], ['list', 'form'])

    def test_many2many_selectors_do_not_create_records(self):
        view_fields = {
            'control_design_view': (
                'risk_factor_id', 'control_type_id', 'security_property_id',
                'cybersecurity_concept_id', 'operational_capability_id', 'security_domain_id',
            ),
            'control_design_form': (
                'risk_factor_id', 'control_type_id', 'security_property_id',
                'cybersecurity_concept_id', 'operational_capability_id', 'security_domain_id',
            ),
            'company_risk_treeview': ('company_objective_id', 'risk_classification'),
            'company_risk_form': ('company_objective_id', 'risk_classification'),
        }
        for view_id, fields in view_fields.items():
            view = self.env.ref(f'grcbit_risk_management.{view_id}')
            arch = etree.fromstring(view.arch_db.encode())
            for field in fields:
                with self.subTest(view=view_id, field=field):
                    nodes = arch.xpath(f".//field[@name='{field}']")
                    self.assertEqual(len(nodes), 1)
                    options = literal_eval(nodes[0].get('options', '{}'))
                    self.assertTrue(options.get('no_create'))
                    self.assertTrue(options.get('no_create_edit'))
