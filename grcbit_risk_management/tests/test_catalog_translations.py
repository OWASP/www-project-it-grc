from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from xml.etree import ElementTree

from psycopg2 import IntegrityError
from odoo.tests import TransactionCase


class TestCatalogTranslations(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.lang']._activate_lang('es_ES')
        cls.env['ir.module.module']._get('grcbit_risk_management')._update_translations(['es_ES'])

    def test_seeded_catalogues_translate_names_and_descriptions(self):
        files = (
            'impact_level_data.xml', 'probability_level_data.xml', 'risk_level_data.xml',
            'inherent_risk_level_data.xml', 'control_design_criteria_data.xml',
            'control_evaluation_criteria_data.xml', 'risk_classification_data.xml',
            'impact_category_data.xml',
        )
        data_dir = Path(__file__).resolve().parents[1] / 'data'
        counts = {}
        for filename in files:
            for record in ElementTree.parse(data_dir / filename).getroot().iter():
                if record.tag not in ('record', 'function'):
                    continue
                model = record.attrib['model']
                counts[model] = counts.get(model, 0) + 1
                if record.tag == 'function':
                    xmlid, source_name, source_description = [value.text for value in record.findall('value')]
                    fields = [('name', source_name), ('description', source_description)]
                else:
                    xmlid = record.attrib['id']
                    fields = [(field.attrib['name'], field.text) for field in record.findall('field')]
                item = self.env.ref('grcbit_risk_management.' + xmlid)
                for name, source in fields:
                    if name not in ('name', 'description') or not source:
                        continue
                    with self.subTest(model=model, record=xmlid, field=name):
                        self.assertEqual(item.with_context(lang='en_US')[name], source)
                        self.assertTrue(item.with_context(lang='es_ES')[name])
                        self.assertNotEqual(item.with_context(lang='es_ES')[name], source)
        self.assertEqual(counts['risk.classification'], 7)
        self.assertEqual(counts['impact.category'], 6)
        self.assertEqual(
            self.env.ref('grcbit_risk_management.control_design_criteria_1')
            .with_context(lang='es_ES').description,
            'El control no existe, no está documentado o falla consistentemente en mitigar el riesgo.',
        )
        combination = self.env.ref('grcbit_risk_management.inherent_risk_level_5_5')
        self.assertEqual(combination.with_context(lang='es_ES').risk_level_name, 'Crítico')
        residual = self.env.ref('grcbit_risk_management.residual_risk_5_4')
        self.assertEqual(residual.with_context(lang='es_ES').residual_risk_level_name, 'Moderado')

    def test_risk_created_and_updated_in_spanish_keeps_canonical_labels(self):
        risk = self.env['risk.factor'].with_context(lang='es_ES').create({
            'name': 'Risk translation test',
            'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_5').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_5').id,
            'responsible': self.env['hr.employee'].create({'name': 'Owner'}).id,
            'quantification': 1,
            'residual_risk': 'High',
        })
        self.assertEqual((risk.inherent_risk, risk.inherent_risk_display, risk.inherent_risk_value),
                         ('Critical', 'Crítico', 5))
        self.assertEqual((risk.residual_risk, risk.residual_risk_display, risk.residual_risk_value),
                         ('High', 'Alto', 4))
        english = risk.with_context(lang='en_US')
        self.assertEqual((english.inherent_risk_display, english.residual_risk_display), ('Critical', 'High'))
        risk.impact_level_id = self.env.ref('grcbit_risk_management.impact_level_2')
        self.assertEqual((risk.inherent_risk, risk.inherent_risk_display, risk.inherent_risk_value),
                         ('Moderate', 'Moderado', 3))
        self.assertEqual(english.inherent_risk_display, 'Moderate')

    def test_translations_do_not_bypass_unique_source_name(self):
        category = self.env['impact.category'].with_context(lang='en_US').create({
            'name': 'Unique source name', 'description': 'Description',
        })
        category.with_context(lang='es_ES').name = 'Nombre traducido'
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            self.env['impact.category'].with_context(lang='en_US').create({
                'name': 'Unique source name', 'description': 'Another description',
            })

    def test_seed_does_not_replace_existing_custom_category(self):
        for model in ('risk.classification', 'impact.category'):
            xmlid = 'test_existing_' + model.replace('.', '_')
            category = self.env[model].with_context(lang='en_US').create({
                'name': 'Existing category', 'description': 'Custom description', 'active': False,
            })
            self.env[model]._seed_catalog_category(
                xmlid, 'Existing category', 'Default description',
            )
            self.assertEqual(category.description, 'Custom description')
            self.assertFalse(category.active)
            self.assertFalse(self.env.ref(
                'grcbit_risk_management.' + xmlid, raise_if_not_found=False,
            ))
            self.assertEqual(self.env.ref(
                'grcbit_risk_management.' + xmlid + '_name',
            ), category)

    def test_mexican_spanish_catalogue_translation(self):
        self.env['res.lang']._activate_lang('es_MX')
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(['es_MX'])
        category = self.env.ref('grcbit_risk_management.impact_category_operational')
        self.assertEqual(category.with_context(lang='es_MX').name, 'Impacto operativo')
        self.assertNotEqual(category.with_context(lang='es_MX').description,
                            category.with_context(lang='en_US').description)

    def test_risk_register_menu_and_action_names(self):
        self.env['res.lang']._activate_lang('es_MX')
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for xmlid in ('menu_risk_factor', 'risk_factor_action'):
            record = self.env.ref('grcbit_risk_management.' + xmlid)
            for lang, name in (
                ('en_US', 'Risk Register'),
                ('es_ES', 'Registro de riesgos'),
                ('es_MX', 'Registro de riesgos'),
            ):
                with self.subTest(record=xmlid, lang=lang):
                    self.assertEqual(record.with_context(lang=lang).name, name)

    def test_upgrade_replaces_only_old_risk_register_translations(self):
        self.env['res.lang']._activate_lang('es_MX')
        menu = self.env.ref('grcbit_risk_management.menu_risk_factor')
        action = self.env.ref('grcbit_risk_management.risk_factor_action')
        menu.update_field_translations('name', {
            'es_ES': 'Factor de riesgo de TI',
            'es_MX': 'Nombre personalizado',
        })
        action.update_field_translations('name', {
            'es_ES': 'Factor Riesgo',
            'es_MX': 'Factor Riesgo',
        })
        self.env.flush_all()
        path = Path(__file__).resolve().parents[1] / 'migrations/19.0.2.4.0/post-migration.py'
        spec = spec_from_file_location('risk_register_post_migration', path)
        migration = module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr, '19.0.2.3.0')
        self.env.invalidate_all()

        self.assertEqual(menu.with_context(lang='es_ES').name, 'Registro de riesgos')
        self.assertEqual(menu.with_context(lang='es_MX').name, 'Nombre personalizado')
        for lang in ('es_ES', 'es_MX'):
            self.assertEqual(action.with_context(lang=lang).name, 'Registro de riesgos')

    def test_existing_category_translates_name_without_replacing_custom_description(self):
        xmlid = 'impact_category_financial'
        original = self.env.ref('grcbit_risk_management.' + xmlid)
        source_name = original.with_context(lang='en_US').name
        source_description = original.with_context(lang='en_US').description
        self.env['ir.model.data'].search([
            ('module', '=', 'grcbit_risk_management'), ('name', '=', xmlid),
        ]).unlink()
        original.unlink()
        category = self.env['impact.category'].with_context(lang='en_US').create({
            'name': source_name, 'description': 'Custom description',
        })
        self.env['impact.category']._seed_catalog_category(xmlid, source_name, source_description)
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(['es_ES'])
        self.assertEqual(category.with_context(lang='es_ES').name, 'Impacto financiero')
        self.assertEqual(category.with_context(lang='es_ES').description, 'Custom description')
