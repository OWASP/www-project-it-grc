from odoo.tests import TransactionCase


class TestCatalogData(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for lang in ('es_ES', 'es_MX'):
            cls.env['res.lang']._activate_lang(lang)
        cls.env['ir.module.module']._get('grcbit_iso27001')._update_translations(
            ['es_ES', 'es_MX'],
        )

    def test_seeded_domains_and_capabilities_are_translated(self):
        catalogs = {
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
