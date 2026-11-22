from lxml import etree

from odoo.tests import TransactionCase


class TestMenuTitles(TransactionCase):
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
            ('es_ES', 'Gestión de Activos'),
            ('es_MX', 'Gestión de Activos'),
        ):
            self.assertEqual(
                self.env.ref('grcbit_base.menu_asset_management').with_context(lang=lang).name,
                expected,
            )
