from lxml import etree

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form, TransactionCase
from odoo.tests.common import new_test_user


class TestOrganizationalContext(TransactionCase):
    def test_profile_form_and_catalog_relations(self):
        process = self.env['business.process'].create({'process_name': 'Profile process'})
        system = self.env['it.inventory'].create({
            'name': 'Profile system',
            'description': 'System',
            'environment': self.env.ref('grcbit_base.it_environment_production').id,
        })
        vendor = self.env['third.party'].create({'name': 'Profile vendor', 'description': 'Vendor'})
        attachment = self.env['ir.attachment'].create({'name': 'Evidence', 'datas': 'dGVzdA=='})
        data = self.env['data.inventory'].create({
            'name': 'Profile data',
            'description': 'Data',
            'data_classification_id': self.env.ref('grcbit_base.data_classification_public').id,
            'attachment': [(6, 0, attachment.ids)],
        })
        with Form(self.env['organizational.profile'], view='grcbit_risk_management.organizational_profile_form') as form:
            form.name = 'Profile'
            form.process_ids.add(process)
            form.it_asset_ids.add(system)
            form.third_party_ids.add(vendor)
            form.data_inventory_ids.add(data)
            with form.issue_ids.new() as issue:
                issue.name = 'Context issue'
                issue.issue_type = 'internal'
            with form.objective_ids.new() as objective:
                objective.objective_name = 'Objective'
            with form.product_service_ids.new() as product:
                product.name = 'Service'
                product.type_product_service = 'service'
            with form.risk_ids.new() as risk:
                risk.risk_name = 'Strategic risk'
        profile = form.record
        self.assertEqual(profile.issue_count, 1)
        self.assertEqual(profile.risk_count, 1)
        self.assertEqual(profile.objective_ids.objective_name, 'Objective')
        self.assertEqual(profile.product_service_ids.name, 'Service')
        self.assertEqual(profile.process_ids, process)
        self.assertEqual(profile.it_asset_ids, system)
        self.assertEqual(profile.third_party_ids, vendor)
        self.assertEqual(profile.data_inventory_ids, data)
        arch = etree.fromstring(self.env.ref('grcbit_risk_management.organizational_profile_form').arch_db)
        self.assertEqual(
            set(arch.xpath('//notebook/page/@name')),
            {'general_context', 'issues', 'stakeholders', 'requirements', 'objectives',
             'products_services', 'risks', 'related_assets'},
        )

    def test_review_approval_and_dates(self):
        profile = self.env['organizational.profile'].create({'name': 'Review profile'})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            profile.write({'review_date': '2026-03-02', 'next_review_date': '2026-03-01'})
        profile.action_submit_review()
        self.assertEqual(profile.state, 'review')
        profile.action_approve()
        self.assertEqual(profile.state, 'approved')
        self.assertEqual(profile.approved_by_id, self.env.user)
        self.assertTrue(profile.approved_date)
        profile.action_obsolete()
        self.assertFalse(profile.active)
        profile.action_reset_draft()
        self.assertEqual(profile.state, 'draft')
        self.assertTrue(profile.active)
        self.assertFalse(profile.approved_by_id)
        self.assertFalse(profile.approved_date)

    def test_stakeholder_and_requirement_belong_to_same_profile(self):
        first, second = self.env['organizational.profile'].create([
            {'name': 'First profile'}, {'name': 'Second profile'},
        ])
        stakeholder = self.env['organizational.stakeholder'].create({
            'profile_id': first.id, 'name': 'Stakeholder',
        })
        requirement = self.env['organizational.requirement'].create({
            'profile_id': first.id, 'name': 'Requirement', 'stakeholder_id': stakeholder.id,
        })
        self.assertEqual(first.stakeholder_count, 1)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            requirement.profile_id = second
        with self.assertRaises(ValidationError), self.cr.savepoint():
            stakeholder.profile_id = second

    def test_existing_unassigned_records_can_be_assigned(self):
        profile = self.env['organizational.profile'].create({'name': 'Assignment profile'})
        objective = self.env['company.objective'].create({'objective_name': 'Existing objective'})
        product = self.env['company.product.service'].create({
            'name': 'Existing product', 'type_product_service': 'product',
        })
        strategic = self.env['company.risk'].create({
            'risk_name': 'Existing risk', 'company_objective_id': [(4, objective.id)],
        })
        relation = self.env['risk.factor.company.risk'].create({'company_risk_id': strategic.id})
        objective.profile_id = profile
        product.profile_id = profile
        strategic.profile_id = profile
        self.assertEqual(profile.objective_ids, objective)
        self.assertEqual(profile.product_service_ids, product)
        self.assertEqual(profile.risk_ids, strategic)
        self.assertEqual(strategic.company_objective_id, objective)
        self.assertEqual(relation.company_risk_id, strategic)
        profile.unlink()
        self.assertTrue(objective.exists() and product.exists() and strategic.exists())
        self.assertFalse(objective.profile_id or product.profile_id or strategic.profile_id)
        self.assertEqual(strategic.company_objective_id, objective)
        self.assertEqual(relation.company_risk_id, strategic)

    def test_context_permissions_match_profile_permissions(self):
        manager = new_test_user(
            self.env, login='context_manager',
            groups='base.group_user,grcbit_base.group_risk_management',
        )
        guest = new_test_user(
            self.env, login='context_guest',
            groups='base.group_user,grcbit_base.group_guest',
        )
        profile = self.env['organizational.profile'].with_user(manager).create({'name': 'Permission profile'})
        for model, extra in (
            ('organizational.issue', {'issue_type': 'external'}),
            ('organizational.stakeholder', {}),
            ('organizational.requirement', {}),
        ):
            with self.subTest(model=model):
                record = self.env[model].with_user(manager).create({
                    'profile_id': profile.id, 'name': 'Permission record', **extra,
                })
                self.assertEqual(record.with_user(guest).name, 'Permission record')
                with self.assertRaises(AccessError), self.cr.savepoint():
                    record.with_user(guest).write({'name': 'Not allowed'})
