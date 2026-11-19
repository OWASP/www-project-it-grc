from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase


class TestCatalogData(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for lang in ('es_ES', 'es_MX'):
            cls.env['res.lang']._activate_lang(lang)
        cls.env['ir.module.module']._get('grcbit_iso27001')._update_translations(
            ['es_ES', 'es_MX'],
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
            setattr(form, code_field, 'A.1')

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
            'isms_role_action', 'grc_employee_action',
        )
        for xmlid in action_ids:
            action = self.env.ref('grcbit_iso27001.' + xmlid)
            with self.subTest(action=xmlid):
                self.assertEqual(action.view_mode, 'list,form')
                self.assertEqual([view_type for _, view_type in action.views], ['list', 'form'])
