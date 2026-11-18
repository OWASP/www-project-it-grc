from odoo.tests import TransactionCase
from lxml import etree


class TestThirdPartyRisk(TransactionCase):
    def test_smart_buttons_return_only_directly_linked_risks(self):
        environment = self.env['it.environment'].create({'name': 'Test environment'})
        pairs = (
            ('business.process', 'business_process_id', [
                {'process_name': 'First process'}, {'process_name': 'Second process'},
            ]),
            ('it.inventory', 'it_inventory_id', [
                {'name': 'First system', 'description': 'System', 'environment': environment.id},
                {'name': 'Second system', 'description': 'System', 'environment': environment.id},
            ]),
            ('third.party', 'third_party_id', [
                {'name': 'First vendor', 'description': 'Vendor'},
                {'name': 'Second vendor', 'description': 'Vendor'},
            ]),
        )
        values = {
            'name': 'Risk', 'consequence': 'Consequence',
            'impact_level_id': self.env['impact.level'].search([], limit=1).id,
            'probability_level_id': self.env['probability.level'].search([], limit=1).id,
            'responsible': self.env['hr.employee'].create({'name': 'Risk owner'}).id,
            'quantification': 1,
        }
        for model, relation, records in pairs:
            with self.subTest(model=model):
                first, second = self.env[model].create(records)
                action = first.action_open_risk_factors()
                factors = self.env['risk.factor'].with_context(**action['context'])
                linked = factors.create(values)
                other = factors.create(dict(values, **{relation: second.id}))
                unlinked = factors.create(dict(values, **{relation: False}))
                # The relation, not the assessment type, determines membership.
                linked.risk_assessment_type = False
                results = factors.search(action['domain'])
                self.assertIn(linked, results)
                self.assertNotIn(other, results)
                self.assertNotIn(unlinked, results)
                self.assertEqual(linked[relation], first)

    def test_existing_relations_are_visible_when_assessment_type_differs(self):
        arch = etree.fromstring(self.env.ref(
            'grcbit_risk_management.cvss_calculator_risk_factor_inherit_form'
        ).arch_db)
        for field in ('business_process_id', 'third_party_id'):
            expression = arch.xpath("//field[@name='%s']" % field)[0].get('invisible')
            self.assertIn('and not ' + field, expression)
        expression = arch.xpath(
            "//xpath[@expr=\"//field[@name='it_inventory_id']\"]/attribute[@name='invisible']"
        )[0].text
        self.assertIn('and not it_inventory_id', expression)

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
