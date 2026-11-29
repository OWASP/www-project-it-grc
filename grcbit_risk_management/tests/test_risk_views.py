from ast import literal_eval

from lxml import etree

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase


class TestRiskViews(TransactionCase):
    def test_threat_model_editor_and_control_text(self):
        risk = self.env['risk.factor'].create({
            'name': 'Threat model test',
            'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'responsible': self.env.user.id,
            'quantification': 1,
            'threat_model': '<p>Threat <strong>scenario</strong></p>',
        })
        risk.invalidate_recordset(['threat_model'])
        self.assertIn('<strong>scenario</strong>', risk.threat_model)
        view = self.env['risk.factor'].get_view(
            self.env.ref('grcbit_risk_management.risk_factor_form').id, 'form'
        )
        arch = etree.fromstring(view['arch'])
        self.assertEqual(len(arch.xpath("//page[@name='threat_model']/field[@name='threat_model']")), 1)
        control = self.env['control.design'].create({
            'name': 'Text control test',
            'description': 'Purpose',
            'responsible_id': risk.responsible.id,
            'control': 'First line\n' + 'Long control description ' * 30,
        })
        control.invalidate_recordset(['control'])
        self.assertEqual(control.control, 'First line\n' + 'Long control description ' * 30)
        self.assertEqual(control._fields['control'].type, 'text')

    def test_threat_model_spanish_label(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang in ('es_ES', 'es_MX'):
            field = self.env['risk.factor'].with_context(lang=lang).fields_get(['threat_model'])
            self.assertEqual(field['threat_model']['string'], 'Modelo Amenazas')
            view = self.env.ref('grcbit_risk_management.risk_factor_form').with_context(lang=lang)
            page = etree.fromstring(view.arch_db.encode()).xpath("//page[@name='threat_model']")[0]
            self.assertEqual(page.get('string'), 'Modelo Amenazas')

    def test_cve_views_show_it_inventory(self):
        for view_id in ('cve_view', 'cve_form'):
            arch = etree.fromstring(self.env.ref(f'grcbit_risk_management.{view_id}').arch_db.encode())
            inventory = arch.xpath(".//field[@name='it_inventory_id']")
            self.assertEqual(len(inventory), 1)
            self.assertNotIn(inventory[0].get('invisible'), ('1', 'True'))
            self.assertFalse(arch.xpath(".//field[@name='it_component_id']"))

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
    def test_company_risk_views_show_colored_levels(self):
        palette = {
            'decoration-success': 1,
            'decoration-primary': 2,
            'decoration-info': 3,
            'decoration-warning': 4,
            'decoration-danger': 5,
        }
        cases = (
            ('company_risk_treeview', '.', 'column_invisible', False),
            ('company_risk_form', '.', 'invisible', False),
            ('company_risk_kanban', '.', None, True),
            ('organizational_profile_form', ".//field[@name='risk_ids']/list", 'column_invisible', False),
            ('organizational_profile_form', ".//field[@name='risk_ids']/form", 'invisible', False),
        )
        for view_id, path, hidden_attr, readonly in cases:
            arch = etree.fromstring(self.env.ref(f'grcbit_risk_management.{view_id}').arch_db.encode())
            section = arch if path == '.' else arch.xpath(path)[0]
            for name in ('likelihood', 'impact', 'risk_level'):
                with self.subTest(view=view_id, section=path, field=name):
                    field = section.xpath(f".//field[@name='{name}']")[0]
                    expected_widget = 'badge' if readonly or name == 'risk_level' else 'risk_level_many2one'
                    self.assertEqual(field.get('widget'), expected_widget)
                    self.assertIn('risk_level_badge', field.get('class', '').split())
                    for decoration, value in palette.items():
                        self.assertEqual(field.get(decoration), f'{name}_value == {value}')
                    value_field = section.xpath(f".//field[@name='{name}_value']")[0]
                    if hidden_attr:
                        self.assertEqual(value_field.get(hidden_attr), '1')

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
            'probability_level_action', 'impact_level_action',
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
            'control_design_form': (
                'risk_factor_id', 'it_inventory_ids', 'third_party_ids',
                'physical_location_ids', 'business_process_ids',
            ),
            'company_risk_form': ('company_objective_id', 'risk_classification'),
            'organizational_profile_form': (
                'company_objective_id', 'risk_classification',
            ),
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

    def test_control_selector_and_list_columns(self):
        form = etree.fromstring(self.env.ref('grcbit_risk_management.control_design_form').arch_db.encode())
        selector = form.xpath("//page[@name='control_scope']//field[@name='risk_factor_id']")[0]
        self.assertEqual(literal_eval(selector.get('domain')), [('state', '=', 'review')])
        self.assertFalse(self.env['control.design']._fields['risk_factor_id'].domain)
        views = {
            'control_design_view': (
                ('control_design_criteria_id', 'control_evaluation_criteria_id'),
                ('estimated_date', 'risk_factor_id'),
            ),
            'company_product_service_tree_view': (('name',), ('profile_id',)),
            'company_objective_treeview': (('objective_name',), ('profile_id',)),
            'company_risk_treeview': (
                ('risk_name',), ('risk_consequence', 'company_objective_id', 'risk_classification'),
            ),
        }
        for view_id, (visible, absent) in views.items():
            arch = etree.fromstring(self.env.ref('grcbit_risk_management.' + view_id).arch_db.encode())
            for name in visible:
                nodes = arch.xpath(f"./field[@name='{name}']")
                self.assertEqual(len(nodes), 1)
                self.assertNotEqual(nodes[0].get('optional'), 'hide')
            for name in absent:
                self.assertFalse(arch.xpath(f"./field[@name='{name}']"))

    def test_strategic_risk_details_and_level_in_risk_factor(self):
        source = 'First line\n' + 'Long source description ' * 30
        strategic_risk = self.env['company.risk'].create({
            'risk_name': 'Strategic risk',
            'source': source,
            'likelihood': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'impact': self.env.ref('grcbit_risk_management.impact_level_1').id,
        })
        self.assertEqual(strategic_risk._fields['source'].type, 'text')
        strategic_risk.invalidate_recordset(['source'])
        self.assertEqual(strategic_risk.source, source)
        risk = self.env['risk.factor'].create({
            'name': 'Risk factor',
            'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'quantification': 1,
        })
        link = self.env['risk.factor.company.risk'].create({
            'risk_factor_id': risk.id,
            'company_risk_id': strategic_risk.id,
        })
        self.assertEqual(link.risk_level, strategic_risk.risk_level)
        strategic_risk.write({
            'likelihood': self.env.ref('grcbit_risk_management.probability_level_5').id,
            'impact': self.env.ref('grcbit_risk_management.impact_level_5').id,
        })
        self.assertEqual(link.risk_level, self.env.ref('grcbit_risk_management.risk_level_5'))
        action = link.action_open_details()
        self.assertEqual(action['res_model'], 'company.risk')
        self.assertEqual(action['res_id'], strategic_risk.id)
        self.assertEqual(action['views'], [
            (self.env.ref('grcbit_risk_management.company_risk_form').id, 'form'),
        ])
        self.assertEqual(action['target'], 'current')
        link.company_risk_id = False
        self.assertFalse(link.risk_level)
        with self.assertRaises(ValidationError):
            link.action_open_details()

        arch = etree.fromstring(self.env['risk.factor'].get_view(
            self.env.ref('grcbit_risk_management.risk_factor_form').id, 'form',
        )['arch'])
        controls = arch.xpath("//page[@name='controls']/field[@name='control_design_ids']/list")[0]
        for field in ('control_design_criteria_id', 'control_evaluation_criteria_id'):
            self.assertTrue(controls.xpath(f"./field[@name='{field}']"))
        strategic = arch.xpath("//page[@name='company_risk']/field[@name='risk_factor_company_risk_ids']")[0]
        for mode in ('list', 'form'):
            self.assertTrue(strategic.xpath(f"./{mode}//field[@name='risk_level']"))
        self.assertTrue(strategic.xpath("./list/button[@name='action_open_details']"))

    def test_control_register_links_survive_risk_state_changes(self):
        owner = self.env.user
        values = {
            'name': 'Linked risk', 'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'responsible': owner.id, 'quantification': 1,
        }
        risk, other = self.env['risk.factor'].create([values, values])
        risk.action_submit_review()
        controls = self.env['control.design'].create([
            {'name': 'Linked control', 'description': 'Purpose', 'responsible_id': owner.id,
             'risk_factor_id': [(4, risk.id)]},
            {'name': 'Unrelated control', 'description': 'Purpose', 'responsible_id': owner.id,
             'risk_factor_id': [(4, other.id)]},
        ])
        linked, unrelated = controls
        risk.invalidate_recordset(['control_design_ids'])
        self.assertEqual(risk.control_design_ids, linked)
        self.assertEqual(other.control_design_ids, unrelated)
        risk.action_approve()
        linked.invalidate_recordset(['risk_factor_id'])
        self.assertEqual(linked.risk_factor_id, risk)
        self.assertEqual(risk.control_design_ids, linked)
        self.assertEqual(linked.action_open_details()['res_id'], linked.id)
        self.assertEqual(linked.action_open_details()['views'], [
            (self.env.ref('grcbit_risk_management.control_design_form').id, 'form'),
        ])
        arch = etree.fromstring(self.env['risk.factor'].get_view(
            self.env.ref('grcbit_risk_management.risk_factor_form').id, 'form',
        )['arch'])
        section = arch.xpath("//page[@name='controls']/field[@name='control_design_ids']")[0]
        self.assertTrue(section.get('readonly').startswith('(1)'))
        self.assertTrue(section.xpath("./list/field[@name='control_id']"))
        self.assertTrue(section.xpath("./list/button[@name='action_open_details']"))
        linked.action_obsolete()
        risk.invalidate_recordset(['control_design_ids'])
        self.assertIn(linked, risk.with_context(active_test=False).control_design_ids)
        risk.action_reset_draft()
        linked.invalidate_recordset(['risk_factor_id'])
        self.assertEqual(linked.risk_factor_id, risk)
        self.assertEqual(linked.state, 'design')

    def test_control_register_spanish_labels(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        self.env.invalidate_all()
        for lang in ('es_ES', 'es_MX'):
            model = self.env['control.design'].with_context(lang=lang)
            self.assertEqual(model.fields_get(['risk_factor_id'])['risk_factor_id']['string'], 'Registro Riesgos')
            view = self.env.ref('grcbit_risk_management.risk_factor_form').with_context(lang=lang)
            arch = etree.fromstring(view.arch_db.encode())
            self.assertEqual(arch.xpath("//page[@name='controls']/@string"), ['Controles'])

    def test_profile_tab_and_menu_titles_in_spanish(self):
        labels = {
            'issues': ('Factors', 'Factores'),
            'stakeholders': ('Interested Parties', 'Partes Interesadas'),
            'requirements': ('Security Requirements', 'Requerimientos Seguridad'),
            'products_services': ('Products and Services', 'Productos/Servicios'),
        }
        self.env['res.lang']._activate_lang('es_ES')
        self.env['res.lang']._activate_lang('es_MX')
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        view = self.env.ref('grcbit_risk_management.organizational_profile_form')
        for lang in ('en_US', 'es_ES', 'es_MX'):
            arch = etree.fromstring(view.with_context(lang=lang).arch_db.encode())
            for name, translations in labels.items():
                with self.subTest(lang=lang, page=name):
                    self.assertEqual(arch.xpath(f".//page[@name='{name}']")[0].get('string'),
                                     translations[0 if lang == 'en_US' else 1])
            expected = labels['products_services'][0 if lang == 'en_US' else 1]
            for xmlid in ('menu_company_product_service', 'action_company_product_service'):
                self.assertEqual(self.env.ref(f'grcbit_risk_management.{xmlid}').with_context(lang=lang).name,
                                 expected)
