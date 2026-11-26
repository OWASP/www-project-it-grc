import importlib.util
from pathlib import Path

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, TransactionCase
from odoo.tests.common import new_test_user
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
            ('physical.location', 'physical_location_id', [
                {'name': 'First location', 'description': 'Location'},
                {'name': 'Second location', 'description': 'Location'},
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
                results = factors.search(action['domain'])
                self.assertIn(linked, results)
                self.assertNotIn(other, results)
                self.assertNotIn(unlinked, results)
                self.assertEqual(linked[relation], first)

    def test_assessment_view_only_shows_selected_subject(self):
        arch = etree.fromstring(self.env.ref(
            'grcbit_risk_management.cvss_calculator_risk_factor_inherit_form'
        ).arch_db)
        for field, assessment_type in (('business_process_id', 'process'), ('third_party_id', 'vendor'),
                                       ('physical_location_id', 'physical_location')):
            expression = arch.xpath("//field[@name='%s']" % field)[0].get('invisible')
            self.assertEqual(expression, "risk_assessment_type != '%s'" % assessment_type)
        expression = arch.xpath(
            "//xpath[@expr=\"//field[@name='it_inventory_id']\"]/attribute[@name='invisible']"
        )[0].text
        self.assertEqual(expression, "risk_assessment_type != 'it_system'")

    def test_subject_changes_clear_previous_links(self):
        process = self.env['business.process'].create({'process_name': 'Assessment process'})
        vendor = self.env['third.party'].create({'name': 'Assessment vendor', 'description': 'Vendor'})
        inventory = self.env['it.inventory'].create({
            'name': 'Assessment system', 'description': 'System',
            'environment': self.env.ref('grcbit_base.it_environment_production').id,
        })
        risk = self.env['risk.factor'].create({
            'name': 'Subject risk', 'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'responsible': self.env['hr.employee'].create({'name': 'Owner'}).id,
            'quantification': 1, 'it_inventory_id': inventory.id,
        })
        self.assertEqual(risk.risk_assessment_type, 'it_system')
        risk.business_process_id = process
        self.assertEqual(risk.risk_assessment_type, 'process')
        self.assertFalse(risk.it_inventory_id)
        self.assertNotIn(risk, self.env['risk.factor'].search(inventory.action_open_risk_factors()['domain']))
        self.assertIn(risk, self.env['risk.factor'].search(process.action_open_risk_factors()['domain']))
        with Form(risk, view='grcbit_risk_management.risk_factor_form') as form:
            form.risk_assessment_type = 'vendor'
            form.third_party_id = vendor
        self.assertFalse(risk.business_process_id)
        self.assertEqual(risk.third_party_id, vendor)
        risk.risk_assessment_type = False
        self.assertFalse(risk.third_party_id)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            risk.write({'it_inventory_id': inventory.id, 'business_process_id': process.id})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            risk.write({'risk_assessment_type': 'vendor', 'business_process_id': process.id})
        location = self.env['physical.location'].create({'name': 'Assessment site', 'description': 'Site'})
        risk.physical_location_id = location
        self.assertEqual(risk.risk_assessment_type, 'physical_location')
        self.assertFalse(risk.third_party_id)
        self.assertIn(risk, self.env['risk.factor'].search(location.action_open_risk_factors()['domain']))

    def test_approval_workflow_and_review_dates(self):
        user = new_test_user(self.env, login='risk_approver_without_employee',
                             groups='base.group_user,grcbit_base.group_risk_contributor')
        risk = self.env['risk.factor'].with_user(user).create({
            'name': 'Approval risk', 'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'responsible': self.env['hr.employee'].create({'name': 'Owner'}).id,
            'quantification': 1,
        })
        self.assertEqual(risk.state, 'draft')
        with self.assertRaises(UserError):
            risk.action_submit_review()
        self.assertEqual(risk.state, 'draft')
        employee = self.env['hr.employee'].create({'name': 'Approver', 'user_id': user.id})
        risk.action_submit_review()
        with self.assertRaises(ValidationError), self.cr.savepoint():
            risk.write({'next_review_date': '2000-01-01'})
        risk.action_approve()
        self.assertEqual(risk.approved_by_id, employee)
        self.assertTrue(risk.approved_date)
        risk.action_obsolete()
        self.assertFalse(risk.active)
        risk.action_reset_draft()
        self.assertEqual(risk.state, 'draft')
        self.assertTrue(risk.active)
        self.assertFalse(risk.approved_by_id or risk.approved_date)

    def test_approved_form_is_readonly_until_reset(self):
        if not self.env.user.employee_id:
            self.env['hr.employee'].create({'name': 'Approver', 'user_id': self.env.uid})
        risk = self.env['risk.factor'].create({
            'name': 'Locked risk', 'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'responsible': self.env['hr.employee'].create({'name': 'Owner'}).id,
            'quantification': 1,
        })
        risk.write({'state': 'approved'})
        self.assertEqual(risk.approved_date, fields.Date.context_today(risk))
        with Form(risk, view='grcbit_risk_management.risk_factor_form') as form:
            with self.assertRaises(AssertionError):
                form.name = 'Edited'
        risk.action_obsolete()
        with Form(risk.with_context(active_test=False), view='grcbit_risk_management.risk_factor_form') as form:
            with self.assertRaises(AssertionError):
                form.name = 'Edited'
        risk.action_reset_draft()
        with Form(risk, view='grcbit_risk_management.risk_factor_form') as form:
            form.name = 'Edited'
        self.assertEqual(risk.name, 'Edited')

    def test_legacy_associations_migration(self):
        process = self.env['business.process'].create({'process_name': 'Legacy process'})
        vendor = self.env['third.party'].create({'name': 'Legacy vendor', 'description': 'Vendor'})
        values = {
            'name': 'Legacy risk', 'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_1').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_1').id,
            'responsible': self.env['hr.employee'].create({'name': 'Owner'}).id,
            'quantification': 1,
        }
        matching, ambiguous, single, mismatched = self.env['risk.factor'].create([values.copy() for _ in range(4)])
        self.env['risk.factor'].flush_model(['risk_assessment_type', 'business_process_id', 'third_party_id'])
        self.cr.execute("""
            UPDATE risk_factor SET risk_assessment_type = 'process',
                business_process_id = %s, third_party_id = %s WHERE id = %s
        """, (process.id, vendor.id, matching.id))
        self.cr.execute("""
            UPDATE risk_factor SET risk_assessment_type = NULL,
                business_process_id = %s, third_party_id = %s WHERE id = %s
        """, (process.id, vendor.id, ambiguous.id))
        self.cr.execute("""
            UPDATE risk_factor SET risk_assessment_type = NULL, third_party_id = %s WHERE id = %s
        """, (vendor.id, single.id))
        self.cr.execute("""
            UPDATE risk_factor SET risk_assessment_type = 'process', third_party_id = %s WHERE id = %s
        """, (vendor.id, mismatched.id))
        path = Path(__file__).resolve().parents[1] / 'migrations/19.0.2.17.0/pre-migration.py'
        spec = importlib.util.spec_from_file_location('risk_association_migration', path)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.cr, '19.0.2.16.0')
        (matching | ambiguous | single | mismatched).invalidate_recordset()
        self.assertEqual(matching.business_process_id, process)
        self.assertFalse(matching.third_party_id)
        self.assertFalse(ambiguous.business_process_id or ambiguous.third_party_id)
        self.assertEqual(single.risk_assessment_type, 'vendor')
        self.assertEqual(single.third_party_id, vendor)
        self.assertFalse(mismatched.third_party_id)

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
