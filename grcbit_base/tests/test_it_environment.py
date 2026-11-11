from odoo.tests import TransactionCase


class TestItEnvironment(TransactionCase):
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
