from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from lxml import etree

from odoo.tests import TransactionCase


class TestMenuTitles(TransactionCase):
    def test_classification_field_label(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_base')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang, expected in (('en_US', 'Classification'), ('es_ES', 'Clasificación'), ('es_MX', 'Clasificación')):
            label = self.env['data.classification'].with_context(lang=lang).fields_get(['name'])['name']['string']
            self.assertEqual(label, expected)

    def test_asset_menu_titles_match_actions_and_views(self):
        cases = (
            ('menu_data_classification', 'data_classification_action',
             ('data_classification_view', 'data_classification_form'),
             'Data Classifications', 'Clasificaciones Datos'),
            ('menu_third_party', 'third_party_action',
             ('third_party_view', 'third_party_form'), 'Vendors', 'Proveedores'),
            ('menu_business_process', 'business_process_action',
             ('business_process_treeview', 'business_process_formview'),
             'Business Processes', 'Procesos Negocio'),
        )
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_base')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for menu_id, action_id, view_ids, english, spanish in cases:
            for lang, expected in (('en_US', english), ('es_ES', spanish), ('es_MX', spanish)):
                with self.subTest(menu=menu_id, lang=lang):
                    menu = self.env.ref('grcbit_base.' + menu_id).with_context(lang=lang)
                    action = self.env.ref('grcbit_base.' + action_id).with_context(lang=lang)
                    self.assertEqual(menu.name, expected)
                    self.assertEqual(action.name, expected)
                    for view_id in view_ids:
                        view = self.env.ref('grcbit_base.' + view_id).with_context(lang=lang)
                        self.assertEqual(etree.fromstring(view.arch_db.encode()).get('string'), expected)

    def test_asset_management_menu_translation(self):
        self.env['res.lang']._activate_lang('es_ES')
        self.env['res.lang']._activate_lang('es_MX')
        self.env['ir.module.module']._get('grcbit_base')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang, expected in (
            ('en_US', 'Asset Management'),
            ('es_ES', 'Gestión Activos'),
            ('es_MX', 'Gestión Activos'),
        ):
            self.assertEqual(
                self.env.ref('grcbit_base.menu_asset_management').with_context(lang=lang).name,
                expected,
            )

    def test_data_inventory_notebook_translations(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_base')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        pages = {
            'business_process': ('Business Process', 'Proceso Negocio'),
            'it_inventory': ('IT Asset', 'Activo TI'),
            'third_party': ('Vendor', 'Proveedor'),
            'physical_locations': ('Physical Locations', 'Ubicaciones Físicas'),
            'security_requirement': ('Security Requirement', 'Requerimiento Seguridad'),
        }
        buttons = {
            'business_process': ('Open Business Process', 'Abrir Proceso Negocio'),
            'it_inventory': ('Open IT System', 'Abrir Sistema TI'),
            'third_party': ('Open Vendor', 'Abrir Proveedor'),
            'physical_locations': ('Open Physical Location', 'Abrir Ubicación Física'),
        }
        for lang, index in (('en_US', 0), ('es_ES', 1), ('es_MX', 1)):
            view = self.env.ref('grcbit_base.data_inventory_form').with_context(lang=lang)
            arch = etree.fromstring(view.arch_db.encode())
            for name, labels in pages.items():
                with self.subTest(lang=lang, page=name):
                    page = arch.xpath("//page[@name='%s']" % name)[0]
                    self.assertEqual(page.get('string'), labels[index])
                    if name in buttons:
                        self.assertEqual(page.xpath(".//button/@string"), [buttons[name][index]])

    def test_upgrade_preserves_custom_notebook_and_menu_translations(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        menu = self.env.ref('grcbit_base.menu_asset_management')
        view = self.env.ref('grcbit_base.data_inventory_form')
        menu.update_field_translations('name', {
            'es_ES': 'Gestión de Activos',
            'es_MX': 'Menú personalizado',
        })
        view.update_field_translations('arch_db', {
            'es_ES': {
                'Business Process': 'Proceso de negocio',
                'IT Asset': 'Activo de TI',
                'Physical Locations': False,
                'Open Business Process': False,
                'Open Vendor': 'Abrir proveedor personalizado',
            },
            'es_MX': {
                'Business Process': 'Proceso personalizado',
                'IT Asset': 'Activo de TI',
            },
        })
        self.env.flush_all()
        path = Path(__file__).resolve().parents[1] / 'migrations/19.0.1.0.18/post-migration.py'
        spec = spec_from_file_location('base_translation_migration', path)
        migration = module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr, '19.0.1.0.17')
        self.env.flush_all()
        self.env.invalidate_all()

        self.assertEqual(menu.with_context(lang='es_ES').name, 'Gestión Activos')
        self.assertEqual(menu.with_context(lang='es_MX').name, 'Menú personalizado')
        for lang, business in (('es_ES', 'Proceso Negocio'), ('es_MX', 'Proceso personalizado')):
            arch = etree.fromstring(view.with_context(lang=lang).arch_db.encode())
            self.assertEqual(arch.xpath("//page[@name='business_process']/@string"), [business])
            self.assertEqual(arch.xpath("//page[@name='it_inventory']/@string"), ['Activo TI'])
        arch = etree.fromstring(view.with_context(lang='es_ES').arch_db.encode())
        self.assertEqual(arch.xpath("//page[@name='physical_locations']/@string"), ['Ubicaciones Físicas'])
        self.assertEqual(arch.xpath("//page[@name='business_process']//button/@string"), ['Abrir Proceso Negocio'])
        self.assertEqual(arch.xpath("//page[@name='third_party']//button/@string"), ['Abrir proveedor personalizado'])
