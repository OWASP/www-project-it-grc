from lxml import etree

from odoo.tests import TransactionCase


class TestItEnvironment(TransactionCase):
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
