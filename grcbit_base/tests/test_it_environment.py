from lxml import etree

from odoo.tests import TransactionCase


class TestItEnvironment(TransactionCase):
    def test_responsibility_fields_use_users(self):
        for model, field in (
            ('it.inventory', 'responsible'),
            ('data.inventory', 'owner'),
            ('physical.location', 'point_of_contact'),
            ('business.process', 'process_owner'),
            ('it.inventory.it.component', 'responsible'),
        ):
            with self.subTest(model=model, field=field):
                self.assertEqual(self.env[model]._fields[field].comodel_name, 'res.users')

    def test_active_is_hidden_in_environment_views(self):
        model = self.env['it.environment']
        for view_name, view_type, attribute in (
            ('it_environment_listview', 'list', 'column_invisible'),
            ('it_environment_formview', 'form', 'invisible'),
        ):
            with self.subTest(view=view_name):
                view = self.env.ref('grcbit_base.' + view_name)
                arch = etree.fromstring(model.get_view(view.id, view_type)['arch'])
                fields = arch.xpath("//field[@name='active']")
                self.assertEqual(len(fields), 1)
                self.assertEqual(fields[0].get(attribute), '1')

    def test_custom_environment_and_existing_defaults(self):
        production = self.env.ref('grcbit_base.it_environment_production')
        self.assertEqual(production.name, 'Production')
        self.assertEqual(self.env.ref('grcbit_base.it_environment_development').name, 'Development')
        self.assertEqual(self.env.ref('grcbit_base.it_environment_staging').name, 'Staging')
        self.assertEqual(self.env.ref('grcbit_base.it_environment_testing').name, 'Testing')

        custom = self.env['it.environment'].create({'name': 'Custom'})
        system = self.env['it.inventory'].create({
            'name': 'Test system',
            'description': 'Test system description',
            'environment': custom.id,
        })
        custom.name = 'QA'
        self.assertEqual(system.environment.name, 'QA')
        custom.active = False
        self.assertEqual(system.environment, custom)

    def test_inventory_responsible_is_user_and_visible(self):
        user = self.env.user
        system = self.env['it.inventory'].create({
            'name': 'Responsible system',
            'description': 'Test system',
            'environment': self.env.ref('grcbit_base.it_environment_production').id,
            'responsible': user.id,
        })
        self.assertEqual(system.responsible, user)
        arch = etree.fromstring(self.env.ref('grcbit_base.it_inventory_form').arch_db)
        self.assertTrue(arch.xpath('/form/sheet/group/group/field[@name="responsible"]'))


    def test_environment_name_and_components_menu_in_spanish(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_base')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang in ('es_ES', 'es_MX'):
            self.assertEqual(
                self.env['it.environment'].with_context(lang=lang).fields_get(['name'])['name']['string'],
                'Entorno TI',
            )
            self.assertEqual(
                self.env.ref('grcbit_base.menu_it_components').with_context(lang=lang).name,
                'Componentes TI',
            )

    def test_spanish_field_labels_and_view_overrides(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_base')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang in ('es_ES', 'es_MX'):
            labels = self.env['business.process'].with_context(lang=lang).fields_get(['process_name'])
            self.assertEqual(labels['process_name']['string'], 'Proceso Negocio')
            view = self.env.ref('grcbit_base.it_inventory_form').with_context(lang=lang)
            arch = etree.fromstring(view.arch_db)
            self.assertEqual(
                set(arch.xpath("//field[@name='business_justification']/@string")),
                {'Justificación Negocio'},
            )
            self.assertEqual(
                set(arch.xpath("//field[@name='is_open']/@string")),
                {'Expuesto Internet'},
            )

    def test_requested_catalog_labels_in_english_and_spanish(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_base')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        expected = {
            'it.environment': ('name', 'IT Environment', 'Entorno TI'),
            'tcp.ports': ('name', 'TCP Port', 'Puerto TCP'),
            'it.components': ('name', 'IT Component', 'Componente TI'),
            'data.classification': ('name', 'Data Classification', 'Clasificación Datos'),
            'business.process': ('process_name', 'Business Process', 'Proceso Negocio'),
            'physical.location': ('name', 'Physical Location', 'Ubicación Física'),
            'third.party': ('name', 'Vendor', 'Proveedor'),
            'it.inventory': ('name', 'IT System', 'Sistema TI'),
            'data.inventory': ('name', 'Data Asset', 'Activo Datos'),
        }
        for model, (field, english, spanish) in expected.items():
            with self.subTest(model=model):
                self.assertEqual(
                    self.env[model].with_context(lang='en_US').fields_get([field])[field]['string'],
                    english,
                )
                for lang in ('es_ES', 'es_MX'):
                    self.assertEqual(
                        self.env[model].with_context(lang=lang).fields_get([field])[field]['string'],
                        spanish,
                    )
