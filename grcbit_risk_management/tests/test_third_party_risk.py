from odoo.tests import TransactionCase


class TestThirdPartyRisk(TransactionCase):
    def test_it_inventory_risk_action_filters_and_defaults_it_inventory(self):
        environment = self.env['it.environment'].create({'name': 'Test environment'})
        inventory = self.env['it.inventory'].create({
            'name': 'Risk system',
            'description': 'System description',
            'environment': environment.id,
        })

        action = inventory.action_open_risk_factors()

        self.assertEqual(action['res_model'], 'risk.factor')
        self.assertEqual(action['domain'], [('it_inventory_id', '=', inventory.id)])
        self.assertEqual(action['context'], {
            'default_it_inventory_id': inventory.id,
            'default_risk_assessment_type': 'it_system',
        })

    def test_business_process_risk_action_filters_and_defaults_business_process(self):
        process = self.env['business.process'].create({
            'process_name': 'Risk process',
            'description': 'Process description',
        })

        action = process.action_open_risk_factors()

        self.assertEqual(action['res_model'], 'risk.factor')
        self.assertEqual(action['domain'], [('business_process_id', '=', process.id)])
        self.assertEqual(action['context'], {
            'default_business_process_id': process.id,
            'default_risk_assessment_type': 'process',
        })

    def test_risk_factor_action_filters_and_defaults_vendor(self):
        vendor, other_vendor = self.env['third.party'].create([
            {'name': 'Risk vendor', 'description': 'Vendor description'},
            {'name': 'Other risk vendor', 'description': 'Vendor description'},
        ])
        action = vendor.action_open_risk_factors()
        self.assertEqual(action['res_model'], 'risk.factor')

        values = {
            'name': 'Vendor risk',
            'consequence': 'Consequence',
            'impact_level_id': self.env['impact.level'].search([], limit=1).id,
            'probability_level_id': self.env['probability.level'].search([], limit=1).id,
            'responsible': self.env['hr.employee'].create({'name': 'Risk owner'}).id,
            'quantification': 1,
        }
        factors = self.env['risk.factor'].with_context(**action['context'])
        linked = factors.create(values)
        other = factors.create(dict(values, third_party_id=other_vendor.id))
        unlinked = factors.create(dict(values, third_party_id=False))
        self.assertEqual(linked.risk_assessment_type, 'vendor')
        self.assertEqual(linked.third_party_id, vendor)
        results = factors.search(action['domain'])
        self.assertIn(linked, results)
        self.assertNotIn(other, results)
        self.assertNotIn(unlinked, results)
