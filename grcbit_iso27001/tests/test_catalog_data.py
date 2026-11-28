from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase
from lxml import etree


class TestCatalogData(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for lang in ('es_ES', 'es_MX'):
            cls.env['res.lang']._activate_lang(lang)
        cls.env['ir.module.module']._get('grcbit_iso27001')._update_translations(
            ['es_ES', 'es_MX'],
        )

    def test_isms_menu_name(self):
        menu = self.env.ref('grcbit_iso27001.menu_control_attribute')
        for lang in ('en_US', 'es_ES', 'es_MX'):
            self.assertEqual(menu.with_context(lang=lang).name, 'ISMS')

    def test_control_attributes_menu_groups_catalogs(self):
        parent = self.env.ref('grcbit_iso27001.menu_control_attribute')
        group = self.env.ref('grcbit_iso27001.menu_isms_control_attributes')
        self.assertEqual(group.parent_id, parent)
        for lang, name in (
            ('en_US', 'Control Attributes'),
            ('es_ES', 'Atributos Control'),
            ('es_MX', 'Atributos Control'),
        ):
            self.assertEqual(group.with_context(lang=lang).name, name)
        for xmlid in (
            'menu_control_category', 'menu_control_type', 'menu_security_property',
            'menu_cybersecurity_concept', 'menu_opertaional_capability',
            'menu_security_domain',
        ):
            self.assertEqual(self.env.ref('grcbit_iso27001.' + xmlid).parent_id, group)
        self.assertFalse(self.env.ref('grcbit_iso27001.menu_isms_issue_category', raise_if_not_found=False))
        self.assertEqual(
            self.env.ref('grcbit_risk_management.menu_organizational_issue_category').parent_id,
            self.env.ref('grcbit_risk_management.menu_risk_context'),
        )

    def test_control_display_names_for_incomplete_records(self):
        for model, code_field, view in (
            ('control.category', 'id_control_category', 'control_category_form'),
            ('iso.control', 'id_iso_control', 'iso_control_form'),
        ):
            for code, name, expected in (
                (False, False, False),
                ('A.1', False, 'A.1'),
                (False, 'Example', 'Example'),
                ('A.1', 'Example', 'A.1 Example'),
            ):
                with self.subTest(model=model, code=code, name=name):
                    record = self.env[model].new({code_field: code, 'name': name})
                    self.assertEqual(record.display_name or False, expected)
            form = Form(self.env[model], view='grcbit_iso27001.' + view)
            form.name = 'Example'
            if model == 'control.category':
                setattr(form, code_field, 'A.1')
            else:
                with self.assertRaises(AssertionError):
                    form.id_iso_control = 'A.1'

    def test_control_name_search_by_code_and_translated_name(self):
        for model, xmlid, code_field in (
            ('iso.control', 'catalog_iso_control_001', 'id_iso_control'),
            ('control.category', 'organizational_control', 'id_control_category'),
        ):
            record = self.env.ref('grcbit_iso27001.' + xmlid)
            for lang in ('en_US', 'es_ES', 'es_MX'):
                records = self.env[model].with_context(lang=lang)
                translated = record.with_context(lang=lang)
                domain = [('id', '=', record.id)]
                for term in (record[code_field], translated.name):
                    with self.subTest(model=model, lang=lang, term=term):
                        self.assertEqual(
                            records.name_search(term, domain=domain),
                            [(record.id, translated.display_name)],
                        )
                self.assertEqual(records.name_search('', domain=domain), [(record.id, translated.display_name)])
                self.assertFalse(records.name_search(record[code_field], domain=domain, operator='not ilike'))
                self.assertFalse(records.name_search(record[code_field], domain=[('id', '=', 0)]))

    def test_seeded_iso_controls_and_translations(self):
        controls = self.env['iso.control']
        for number in range(1, 47):
            control = self.env.ref(f'grcbit_iso27001.catalog_iso_control_{number:03d}')
            controls |= control
            self.assertTrue(control.id_iso_control.startswith('ISO-'))
            for field in (
                'control_category_id', 'control_type_id', 'security_property_id',
                'cybersecurity_concept_id', 'operational_capability_id', 'security_domain_id',
            ):
                self.assertTrue(control[field], (number, field))
            for field in ('name', 'control', 'purpose', 'guidance', 'other_information'):
                english = control.with_context(lang='en_US')[field]
                self.assertTrue(english, (number, field))
                for lang in ('es_ES', 'es_MX'):
                    self.assertNotEqual(control.with_context(lang=lang)[field], english, (number, field, lang))
        self.assertEqual(len(controls), 46)
        self.assertEqual(len(set(controls.mapped('id_iso_control'))), 46)
        first = self.env.ref('grcbit_iso27001.catalog_iso_control_001')
        self.assertEqual(first.control_category_id, self.env.ref('grcbit_iso27001.organizational_control'))
        self.assertEqual(first.control_type_id, self.env.ref('grcbit_iso27001.preventive_control'))
        self.assertEqual(
            set(first.security_property_id.ids),
            {self.env.ref('grcbit_iso27001.' + xmlid).id for xmlid in (
                'confidentiality_property', 'integrity_property', 'availability_property',
            )},
        )

    def test_iso_control_sequence_skips_existing_ids_and_copies(self):
        original = self.env.ref('grcbit_iso27001.catalog_iso_control_001')
        legacy = original.copy({'name': 'Legacy ISO control for sequence test'})
        occupied = self.env['ir.sequence'].next_by_code('iso.control.sequence')
        legacy.id_iso_control = occupied
        copied = original.copy({'name': 'Copied ISO control for sequence test'})
        self.assertNotIn(copied.id_iso_control, (original.id_iso_control, occupied))
        self.assertTrue(copied.id_iso_control.startswith('ISO-'))

    def test_control_design_attributes_are_optional_and_grouped(self):
        fields = (
            'control_type_id', 'security_property_id', 'cybersecurity_concept_id',
            'operational_capability_id', 'security_domain_id',
        )
        design = self.env['control.design']
        for field in fields:
            self.assertFalse(design._fields[field].required)
        self.assertEqual(design._fields['iso_control_id'].comodel_name, 'iso.control')
        for lang, label in (
            ('en_US', 'ISO Controls'),
            ('es_ES', 'Controles ISO'),
            ('es_MX', 'Controles ISO'),
        ):
            self.assertEqual(design.with_context(lang=lang).fields_get(['iso_control_id'])['iso_control_id']['string'], label)
        arch = etree.fromstring(self.env.ref('grcbit_iso27001.control_design_iso_control_form').arch_db)
        page = arch.xpath("//page[@name='control_attributes']")[0]
        self.assertEqual(set(page.xpath(".//field/@name")), set(fields))
        iso_page = arch.xpath("//page[@name='iso_control']")[0]
        self.assertTrue(iso_page.xpath(".//field[@name='iso_control_id']/list/button[@name='action_view_details']"))
        iso_list = etree.fromstring(self.env.ref('grcbit_iso27001.iso_control_view').arch_db)
        self.assertEqual(iso_list.xpath("//field[@name='control']/@optional"), ['hide'])
        employee = self.env.user
        control = self.env.ref('grcbit_iso27001.catalog_iso_control_001')
        record = design.create({
            'name': 'Control without attributes',
            'description': 'Description',
            'responsible_id': employee.id,
            'iso_control_id': [(6, 0, control.ids)],
        })
        self.assertEqual(record.iso_control_id, control)
        self.assertEqual(control.action_view_details()['res_id'], control.id)

    def test_statement_metrics_follow_iso_assignments(self):
        iso = self.env.ref('grcbit_iso27001.catalog_iso_control_001')
        other = self.env.ref('grcbit_iso27001.catalog_iso_control_002')
        statements = self.env['statement.applicability']
        first = statements.create({'name': iso.id, 'is_applicable': True, 'reason_selection': 'Included'})
        second = statements.create({'name': other.id, 'is_applicable': True, 'reason_selection': 'Included'})
        employee = self.env.user
        level2 = self.env.ref('grcbit_risk_management.control_design_criteria_2')
        level4 = self.env.ref('grcbit_risk_management.control_design_criteria_4')
        evaluation = self.env.ref('grcbit_risk_management.control_evaluation_criteria_5')
        design = self.env['control.design'].create({
            'name': 'ISO coverage test', 'description': 'Test', 'responsible_id': employee.id,
            'iso_control_id': [(6, 0, iso.ids)], 'control_design_criteria_id': level2.id,
        })
        self.assertEqual((first.control_coverage_percentage, first.control_status, first.iso_control_design, first.iso_control_effectiveness), (100, 25, 40, 0))
        self.assertEqual(second.control_coverage_percentage, 0)
        another = self.env['control.design'].create({
            'name': 'Second ISO coverage test', 'description': 'Test', 'responsible_id': employee.id,
            'iso_control_id': [(6, 0, (iso | other).ids)],
            'control_design_criteria_id': level4.id, 'control_evaluation_criteria_id': evaluation.id,
        })
        self.assertEqual((first.control_status, first.iso_control_design, first.iso_control_effectiveness), (25, 60, 50))
        self.assertEqual(second.control_coverage_percentage, 100)
        design.write({'state': 'in_progress'})
        self.assertEqual(first.control_status, 37.5)
        level2.level = 6
        self.assertEqual(first.iso_control_design, 90)
        another.active = False
        self.assertEqual((first.control_status, first.iso_control_design, first.iso_control_effectiveness), (50, 100, 0))
        self.assertEqual(second.control_coverage_percentage, 0)
        first.is_applicable = False
        self.assertEqual((first.control_coverage_percentage, first.control_status, first.iso_control_design), (0, 0, 0))
        first.is_applicable = True
        design.iso_control_id = [(5, 0, 0)]
        self.assertEqual((first.control_coverage_percentage, first.control_status), (0, 0))
        design.iso_control_id = [(4, iso.id)]
        html, _ = self.env['ir.actions.report']._render_qweb_html(
            'grcbit_iso27001.statement_applicability_print_template', [first.id],
        )
        self.assertIn(b'ISO coverage test', html)
        design.unlink()
        self.assertEqual(first.control_coverage_percentage, 0)

    def test_statement_requires_selection_reason(self):
        iso = self.env.ref('grcbit_iso27001.catalog_iso_control_001')
        self.assertTrue(self.env['statement.applicability']._fields['reason_selection'].required)
        with self.assertRaises(AssertionError):
            with Form(self.env['statement.applicability']) as form:
                form.name = iso

    def test_existing_catalog_columns_support_translations(self):
        tables = (
            'control_type', 'cybersecurity_concept', 'security_property',
            'operational_capability', 'security_domain', 'control_category',
        )
        self.env.cr.execute("""
            SELECT table_name, column_name, udt_name
              FROM information_schema.columns
             WHERE table_schema = current_schema()
               AND table_name IN %s
               AND column_name IN ('name', 'description')
        """, [tables])
        self.assertEqual(
            set(self.env.cr.fetchall()),
            {(table, field, 'jsonb') for table in tables for field in ('name', 'description')},
        )

    def test_seeded_domains_and_capabilities_are_translated(self):
        catalogs = {
            'control.category': (
                'organizational_control',
                'personal_control',
                'physical_control',
                'technological_control',
            ),
            'control.type': (
                'preventive_control',
                'detective_control',
                'corrective_control',
            ),
            'cybersecurity.concept': (
                'identify_concept',
                'protect_concept',
                'detect_concept',
                'reply_concept',
                'recover_concept',
            ),
            'security.property': (
                'confidentiality_property',
                'integrity_property',
                'availability_property',
            ),
            'security.domain': (
                'government_ecosystem_domain',
                'protection_domain',
                'defense_domain',
                'resilience_domain',
            ),
            'operational.capability': (
                'asset_management_capability',
                'information_protection_capability',
                'human_resources_security_capability',
                'physic_security_capability',
                'systems_networks_security_capability',
                'apps_security_capability',
                'secure_settings_capability',
                'identity_access_mngmt_capability',
                'threat_vulnerability_mngmt_capability',
                'continuity_capability',
                'supplier_relationshio_security_capability',
                'compliance_legal_capability',
                'security_information_mngmt_capability',
                'security_information_assurance_capability',
                'government_capability',
            ),
        }
        for model, xmlids in catalogs.items():
            for xmlid in xmlids:
                record = self.env.ref('grcbit_iso27001.' + xmlid)
                self.assertEqual(record._name, model)
                for field in ('name', 'description'):
                    english = record.with_context(lang='en_US')[field]
                    self.assertTrue(english)
                    for lang in ('es_ES', 'es_MX'):
                        with self.subTest(xmlid=xmlid, field=field, lang=lang):
                            spanish = record.with_context(lang=lang)[field]
                            self.assertTrue(spanish)
                            self.assertNotEqual(spanish, english)

        domain = self.env.ref('grcbit_iso27001.government_ecosystem_domain')
        self.assertEqual(
            domain.with_context(lang='en_US').name,
            '#Governance_and_Ecosystem',
        )
        self.assertEqual(
            domain.with_context(lang='es_MX').name,
            '#Gobernanza_y_ecosistema',
        )
        translated_names = (
            ('preventive_control', '#Preventive', '#Preventivo'),
            ('reply_concept', '#Respond', '#Responder'),
            ('confidentiality_property', '#Confidentiality', '#Confidencialidad'),
        )
        for xmlid, english, spanish in translated_names:
            record = self.env.ref('grcbit_iso27001.' + xmlid)
            self.assertEqual(record.with_context(lang='en_US').name, english)
            self.assertEqual(record.with_context(lang='es_ES').name, spanish)
            self.assertEqual(record.with_context(lang='es_MX').name, spanish)

    def test_existing_category_is_preserved_and_not_duplicated(self):
        categories = self.env['control.category'].with_context(lang='en_US')
        category = categories.create({
            'id_control_category': 'test-5',
            'name': 'Custom category',
            'description': 'Custom description',
            'active': False,
        })
        arguments = ('test_category', 'test-5', 'Default category', 'Default description')
        categories._seed_iso_category(*arguments)
        categories._seed_iso_category(*arguments)
        self.assertEqual(self.env.ref('grcbit_iso27001.test_category_existing'), category)
        self.assertEqual(category.name, 'Custom category')
        self.assertEqual(category.description, '<p>Custom description</p>')
        self.assertFalse(category.active)
        self.assertEqual(
            categories.with_context(active_test=False).search_count([('id_control_category', '=', 'test-5')]),
            1,
        )

    def test_category_name_with_different_code_is_reported(self):
        categories = self.env['control.category'].with_context(lang='en_US')
        categories.create({'id_control_category': 'test-6', 'name': 'Existing category'})
        with self.assertRaises(ValidationError):
            categories._seed_iso_category('test_category_conflict', 'test-7', 'Existing category', 'Description')

    def test_iso_actions_only_use_list_and_form(self):
        action_ids = (
            'statement_applicability_action', 'iso_control_action', 'iso_control_dash',
            'control_category_action', 'control_category_dash', 'control_type_action',
            'security_property_action', 'cybersecurity_concept_action',
            'operational_capability_action', 'security_domain_action',
            'grc_employee_action',
        )
        for xmlid in action_ids:
            action = self.env.ref('grcbit_iso27001.' + xmlid)
            with self.subTest(action=xmlid):
                self.assertEqual(action.view_mode, 'list,form')
                self.assertEqual([view_type for _, view_type in action.views], ['list', 'form'])

    def test_attribute_colors_are_hidden_and_used_by_views(self):
        for model, view_id in (
            ('control.type', 'control_type_view'),
            ('security.property', 'security_property_view'),
            ('cybersecurity.concept', 'cybersecurity_concept_view'),
            ('operational.capability', 'operational_capability_view'),
            ('security.domain', 'security_domain_view'),
        ):
            with self.subTest(model=model):
                record = self.env[model].create({
                    'name': 'Color test ' + model, 'description': 'Test',
                })
                self.assertIn(record.color, range(1, 12))
                arch = etree.fromstring(self.env.ref('grcbit_iso27001.' + view_id).arch_db)
                self.assertEqual(arch.xpath("//field[@name='color']/@column_invisible"), ['1'])
                self.assertEqual(arch.xpath("//field[@name='name']/@widget"), ['data_classification_badge'])
        self.assertFalse(self.env.get('isms.role'))
