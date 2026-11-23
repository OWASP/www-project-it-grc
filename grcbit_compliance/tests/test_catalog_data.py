from pathlib import Path
from xml.etree import ElementTree

from psycopg2 import IntegrityError
from odoo.tests import TransactionCase


class TestComplianceCatalogData(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for lang in ('es_ES', 'es_MX'):
            cls.env['res.lang']._activate_lang(lang)
        cls.env['ir.module.module']._get('grcbit_compliance')._update_translations(
            ['es_ES', 'es_MX'],
        )

    def test_compliance_menu_name(self):
        menu = self.env.ref('grcbit_compliance.menu_compliance')
        for lang, name in (('en_US', 'Compliance'), ('es_ES', 'Cumplimiento'), ('es_MX', 'Cumplimiento')):
            self.assertEqual(menu.with_context(lang=lang).name, name)

    def test_catalog_records_relations_and_translations(self):
        data_dir = Path(__file__).resolve().parents[1] / 'data'
        catalogs = (
            ('compliance.version', 11, None),
            ('compliance.control.objective', 26, 'compliance_version_id'),
            ('compliance.control', 118, 'compliance_control_objective_id'),
        )
        for model, expected_count, parent_field in catalogs:
            root = ElementTree.parse(data_dir / (model + '.xml')).getroot()
            records = root.findall('./data/record')
            self.assertEqual(len(records), expected_count)
            for entry in records:
                xmlid = entry.attrib['id']
                fields = {field.attrib['name']: field for field in entry.findall('field')}
                with self.subTest(model=model, xmlid=xmlid):
                    record = self.env.ref('grcbit_compliance.' + xmlid)
                    self.assertEqual(record._name, model)
                    english = record.with_context(lang='en_US')
                    self.assertEqual(english.name, fields['name'].text)
                    if parent_field:
                        parent = self.env.ref(
                            'grcbit_compliance.' + fields[parent_field].attrib['ref']
                        )
                        self.assertEqual(record[parent_field], parent)
                    self.assertIn(fields['description'].text, str(english.description))
                    for lang in ('es_ES', 'es_MX'):
                        spanish = record.with_context(lang=lang)
                        self.assertTrue(spanish.description)
                        self.assertNotEqual(spanish.description, english.description)

        control = self.env.ref('grcbit_compliance.control_nist_ai_rmf_1_0_govern_001')
        self.assertEqual(control.with_context(lang='es_MX').name, 'GOBERNAR 1')
        self.assertEqual(control.compliance_control_objective_id.name, 'GOVERN')
        objective = control.compliance_control_objective_id
        self.assertIn(control, objective.compliance_control_ids)
        self.assertIn(objective, objective.compliance_version_id.compliance_control_objective_ids)

    def test_source_names_remain_unique_after_translation(self):
        models = ('compliance.version', 'compliance.control.objective', 'compliance.control')
        for model in models:
            with self.subTest(model=model):
                record = self.env[model].with_context(lang='en_US').create({
                    'name': 'Unique test catalog name',
                    **(
                        {'compliance_control_objective_id': self.env.ref(
                            'grcbit_compliance.objective_nist_ai_rmf_1_0_govern'
                        ).id}
                        if model == 'compliance.control' else {}
                    ),
                })
                record.with_context(lang='es_ES').name = 'Nombre de prueba único'
                with self.assertRaises(IntegrityError), self.env.cr.savepoint():
                    record.copy({'name': 'Unique test catalog name'})

    def test_removed_iso_compliance_model_and_report_uses_existing_relations(self):
        self.assertNotIn('compliance.iso.control', self.env)
        version = self.env['compliance.version'].create({'name': 'Report test version'})
        objective = self.env['compliance.control.objective'].create({
            'name': 'Report test objective',
            'compliance_version_id': version.id,
        })
        requirement = self.env['compliance.control'].create({
            'name': 'Report test requirement',
            'compliance_control_objective_id': objective.id,
            'description': '<p>Requirement details</p>',
        })
        self.assertEqual(
            version.get_data_records(),
            [[requirement.display_name, requirement.description, '']],
        )
