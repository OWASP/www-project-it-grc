from lxml import etree

from odoo.exceptions import AccessError, ValidationError
from odoo import fields
from odoo.tests import Form, TransactionCase
from odoo.tests.common import new_test_user


class TestOrganizationalContext(TransactionCase):
    def test_context_forms_hide_technical_fields(self):
        for model in ('issue', 'stakeholder', 'requirement'):
            with self.subTest(model=model):
                view = self.env.ref('grcbit_risk_management.organizational_%s_form' % model)
                arch = etree.fromstring(view.arch_db)
                self.assertFalse(arch.xpath("//field[@name='sequence']"))
                self.assertEqual(arch.xpath("//field[@name='active']")[0].get('invisible'), '1')
                self.assertTrue(arch.xpath("//field[@name='profile_id']"))
                self.assertGreaterEqual(len(arch.xpath('/form/sheet/group/group')), 2)
        arch = etree.fromstring(self.env.ref('grcbit_risk_management.organizational_profile_form').arch_db)
        for field in ('issue_ids', 'stakeholder_ids', 'requirement_ids',
                      'objective_ids', 'product_service_ids', 'risk_ids'):
            self.assertFalse(arch.xpath(
                "//field[@name='%s']/form//field[@name='active' or @name='sequence']" % field
            ))
        for view in ('organizational_profile_form', 'company_risk_form'):
            arch = etree.fromstring(self.env.ref('grcbit_risk_management.' + view).arch_db)
            self.assertTrue(arch.xpath("//group[@string='Identification']"))
            self.assertTrue(arch.xpath("//group[@string='Assessment']"))

    def test_strategic_risk_source_uses_full_form_width(self):
        cases = (
            ('company_risk_form', './sheet'),
            ('organizational_profile_form', ".//field[@name='risk_ids']/form"),
        )
        for view_id, form_path in cases:
            with self.subTest(view=view_id):
                arch = etree.fromstring(self.env.ref('grcbit_risk_management.' + view_id).arch_db)
                form = arch.xpath(form_path)[0]
                self.assertEqual(len(form.xpath("./group/field[@name='source']")), 1)
                self.assertFalse(form.xpath("./group/group/field[@name='source']"))

    def test_profile_text_description_can_be_saved_with_chatter_tracking(self):
        profile = self.env['organizational.profile'].create({
            'name': 'Original profile', 'description': 'Original text',
        })
        self.env.cr.flush()
        profile.write({
            'name': 'Updated profile',
            'description': 'Updated text',
        })
        self.env.cr.flush()
        profile.invalidate_recordset(['description'])
        self.assertIn('text', profile.description)
        self.assertIn('Updated', profile.description)
        tracked = profile.message_ids.tracking_value_ids.mapped('field_id.name')
        self.assertIn('name', tracked)
        self.assertNotIn('description', tracked)

    def test_profile_form_and_catalog_relations(self):
        with Form(self.env['organizational.profile'], view='grcbit_risk_management.organizational_profile_form') as form:
            form.name = 'Profile'
            with form.issue_ids.new() as issue:
                issue.name = 'Context issue'
                issue.issue_type = 'internal'
            with form.objective_ids.new() as objective:
                objective.objective_name = 'Objective'
                objective.objective_description = 'Objective description'
            with form.product_service_ids.new() as product:
                product.name = 'Service'
                product.type_product_service = 'service'
                product.description = 'Service description'
            with form.risk_ids.new() as risk:
                risk.risk_name = 'Strategic risk'
        profile = form.record
        self.assertEqual(profile.issue_count, 1)
        self.assertEqual(profile.risk_count, 1)
        self.assertEqual(profile.objective_ids.objective_name, 'Objective')
        self.assertEqual(profile.objective_ids.objective_description, 'Objective description')
        self.assertEqual(profile.product_service_ids.name, 'Service')
        self.assertEqual(profile.product_service_ids.description, 'Service description')
        arch = etree.fromstring(self.env.ref('grcbit_risk_management.organizational_profile_form').arch_db)
        self.assertEqual(
            set(arch.xpath('//notebook/page/@name')),
            {'general_context', 'issues', 'stakeholders', 'requirements', 'objectives',
             'products_services', 'risks'},
        )

    def test_profile_is_readonly_when_approved_or_obsolete(self):
        profile = self.env['organizational.profile'].create({'name': 'Locked profile'})
        for state in ('approved', 'obsolete'):
            profile.write({'state': state})
            with Form(profile, view='grcbit_risk_management.organizational_profile_form') as form:
                with self.assertRaises(AssertionError):
                    form.name = 'Edited'
        profile.action_reset_draft()
        with Form(profile, view='grcbit_risk_management.organizational_profile_form') as form:
            form.name = 'Edited'
        self.assertEqual(profile.name, 'Edited')

    def test_review_approval_and_dates(self):
        profile = self.env['organizational.profile'].create({'name': 'Review profile'})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            profile.write({'review_date': '2026-03-02', 'next_review_date': '2026-03-01'})
        profile.action_submit_review()
        self.assertEqual(profile.state, 'review')
        employee = self.env.user
        profile.action_approve()
        self.assertEqual(profile.state, 'approved')
        self.assertEqual(profile.approved_by_id, employee)
        self.assertTrue(profile.approved_date)
        profile.action_obsolete()
        self.assertFalse(profile.active)
        profile.action_reset_draft()
        self.assertEqual(profile.state, 'draft')
        self.assertTrue(profile.active)
        self.assertFalse(profile.approved_by_id)
        self.assertFalse(profile.approved_date)

    def test_approval_date_on_direct_state_transition(self):
        first, second = self.env['organizational.profile'].create([
            {'name': 'First'}, {'name': 'Second', 'state': 'approved'},
        ])
        self.assertEqual(second.approved_date, fields.Date.context_today(second))
        second.approved_date = '2020-01-01'
        (first | second).write({'state': 'approved'})
        self.assertEqual(first.approved_date, fields.Date.context_today(first))
        self.assertEqual(str(second.approved_date), '2020-01-01')
        arch = etree.fromstring(self.env.ref('grcbit_risk_management.organizational_profile_form').arch_db)
        self.assertEqual(arch.xpath("//field[@name='approved_date']/@readonly"), ['1'])

    def test_removed_context_fields_and_language(self):
        for model, field in (
            ('organizational.issue', 'impact'),
            ('organizational.stakeholder', 'communication'),
            ('organizational.requirement', 'justification'),
            ('organizational.issue', 'relevance'),
            ('organizational.requirement', 'status'),
            ('company.product.service', 'criticality'),
            ('company.product.service', 'dependencies'),
        ):
            self.assertNotIn(field, self.env[model]._fields)
        self.assertEqual(self.env['organizational.stakeholder']._fields['impact'].selection,
                         self.env['organizational.stakeholder']._fields['influence'].selection)
        self.assertIn('is_isms_objective', self.env['company.objective']._fields)
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang, name, kind, review, state in (
            ('en_US', 'Name', 'Factor Type', 'Review Date', 'Approved'),
            ('es_ES', 'Nombre', 'Tipo Factor', 'Fecha Revisión', 'Aprobado'),
            ('es_MX', 'Nombre', 'Tipo Factor', 'Fecha Revisión', 'Aprobado'),
        ):
            self.assertEqual(self.env['organizational.issue'].with_context(lang=lang)
                             .fields_get(['issue_type'])['issue_type']['string'], kind)
            profile_fields = self.env['organizational.profile'].with_context(lang=lang).fields_get(
                ['name', 'review_date', 'state'],
            )
            self.assertEqual(profile_fields['name']['string'], name)
            self.assertEqual(profile_fields['review_date']['string'], review)
            self.assertEqual(dict(profile_fields['state']['selection'])['approved'], state)
            self.assertEqual(
                self.env['organizational.stakeholder'].with_context(lang=lang)
                .fields_get(['impact'])['impact']['string'],
                'Impact' if lang == 'en_US' else 'Impacto',
            )
            self.assertEqual(
                self.env['company.objective'].with_context(lang=lang)
                .fields_get(['is_isms_objective'])['is_isms_objective']['string'],
                'ISMS Objective' if lang == 'en_US' else 'Objetivo SGSI',
            )
            category = self.env.ref('grcbit_risk_management.issue_category_governance').with_context(lang=lang)
            self.assertEqual(category.name, 'Governance and Organization' if lang == 'en_US'
                             else 'Gobierno y organización')
            message = ('The next review date cannot be earlier than the review date.' if lang == 'en_US'
                       else 'La próxima revisión no puede ser anterior a la fecha de revisión.')
            with self.assertRaisesRegex(ValidationError, message), self.cr.savepoint():
                self.env['organizational.profile'].with_context(lang=lang).create({
                    'name': 'Invalid dates', 'review_date': '2026-03-02',
                    'next_review_date': '2026-03-01',
                })
    def test_approval_does_not_require_employee(self):
        user = new_test_user(
            self.env, login='no_employee_approver',
            groups='base.group_user,grcbit_base.group_organizational_context_approver',
        )
        maker = new_test_user(
            self.env, login='no_employee_context_maker',
            groups='base.group_user,grcbit_base.group_risk_contributor',
        )
        profile = self.env['organizational.profile'].with_user(maker).create({'name': 'No employee'})
        profile.action_submit_review()
        profile.with_user(user).action_approve()
        self.assertEqual(profile.approved_by_id, user)

    def test_profile_dates_and_risk_views(self):
        arch = etree.fromstring(self.env.ref('grcbit_risk_management.organizational_profile_form').arch_db)
        self.assertEqual(arch.xpath("/form/sheet/group/group/field[@name='review_date']")[0].get('options'), "{'numeric': True}")
        self.assertFalse(arch.xpath("/form/sheet/group//field[@name='company_id' or @name='owner_id']"))
        for view_name in ('organizational_profile_form', 'company_risk_form'):
            risk_arch = etree.fromstring(self.env.ref('grcbit_risk_management.' + view_name).arch_db)
            self.assertFalse(risk_arch.xpath("//field[@name='legacy_residual_risk']"))
            fields = risk_arch.xpath("//field[@name='acceptance_justification']")
            self.assertEqual(len(fields), 0 if view_name == 'organizational_profile_form' else 1)
            for field in fields:
                self.assertEqual(field.get('invisible'), "treatment_option != 'accept'")
                self.assertEqual(field.get('required'), "treatment_option == 'accept'")
            self.assertEqual(risk_arch.xpath("//field[@name='risk_level' and @readonly='1']")[0].get('readonly'), '1')
        self.assertNotIn('legacy_residual_risk', self.env['company.risk']._fields)
        profile_arch = etree.fromstring(self.env.ref('grcbit_risk_management.organizational_profile_form').arch_db)
        for field_name in ('target', 'indicator'):
            objective_field = profile_arch.xpath(
                "//page[@name='objectives']//form//field[@name='%s']" % field_name,
            )
            self.assertEqual(len(objective_field), 1)
            self.assertEqual(objective_field[0].get('invisible'), 'not is_isms_objective')
        for field_name in ('target_date', 'status'):
            self.assertFalse(profile_arch.xpath(
                "//page[@name='objectives']//field[@name='%s']" % field_name,
            ))
            standalone_arch = etree.fromstring(self.env.ref('grcbit_risk_management.company_objective_form').arch_db)
            self.assertEqual(
                standalone_arch.xpath("//field[@name='%s']/@invisible" % field_name),
                ['not is_isms_objective'],
            )
        for relation, field_name in (
            ('objective_ids', 'objective_description'),
            ('product_service_ids', 'description'),
        ):
            for subview in ('list', 'form'):
                self.assertTrue(profile_arch.xpath(
                    "//field[@name='%s']/%s//field[@name='%s']" % (relation, subview, field_name),
                ))

    def test_accepting_risk_requires_justification(self):
        Risk = self.env['company.risk']
        for justification in (False, '', ' \n\t'):
            with self.subTest(justification=justification):
                with self.assertRaises(ValidationError), self.cr.savepoint():
                    Risk.create({
                        'risk_name': 'Invalid accepted risk',
                        'treatment_option': 'accept',
                        'acceptance_justification': justification,
                    })
        risk = Risk.create({'risk_name': 'Risk', 'treatment_option': 'mitigate'})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            risk.write({'treatment_option': 'accept'})
        risk.write({'treatment_option': 'accept', 'acceptance_justification': 'Risk within tolerance'})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            risk.write({'acceptance_justification': '  '})
        risk.write({'treatment_option': 'transfer', 'acceptance_justification': False})
        self.assertFalse(risk.acceptance_justification)
        profile_arch = etree.fromstring(self.env.ref('grcbit_risk_management.organizational_profile_form').arch_db)
        self.assertFalse(profile_arch.xpath("//field[@name='acceptance_justification']"))

    def test_configurable_issue_category_and_employee_owners(self):
        category = self.env['organizational.issue.category'].create({'name': 'Custom category'})
        profile = self.env['organizational.profile'].create({'name': 'Custom context'})
        issue = self.env['organizational.issue'].create({
            'name': 'Custom issue', 'issue_type': 'external', 'profile_id': profile.id, 'category': category.id,
        })
        self.assertEqual(issue.category, category)
        for model in ('company.objective', 'company.risk'):
            self.assertEqual(self.env[model]._fields['owner_id'].comodel_name, 'res.users')
        self.assertEqual(self.env['organizational.profile']._fields['approved_by_id'].comodel_name, 'res.users')
        for model in ('organizational.profile', 'organizational.issue', 'organizational.stakeholder',
                      'organizational.requirement', 'company.product.service'):
            self.assertNotIn('owner_id', self.env[model]._fields)
        self.assertNotIn('company_id', self.env['organizational.profile']._fields)

    def test_strategic_risk_uses_inherent_risk_matrix(self):
        probability = self.env.ref('grcbit_risk_management.probability_level_4')
        impact = self.env.ref('grcbit_risk_management.impact_level_3')
        matrix = self.env['inherent.risk.level'].search([
            ('probability_level_id', '=', probability.id), ('impact_level_id', '=', impact.id),
        ], limit=1)
        with Form(self.env['organizational.profile'], view='grcbit_risk_management.organizational_profile_form') as form:
            form.name = 'Matrix profile'
            with form.risk_ids.new() as form_risk:
                form_risk.risk_name = 'Inline matrix risk'
                form_risk.likelihood = probability
                form_risk.impact = impact
                self.assertEqual(form_risk.risk_level, matrix.risk_level_id)
        risk = self.env['company.risk'].create({
            'risk_name': 'Matrix risk', 'likelihood': probability.id, 'impact': impact.id,
        })
        self.assertEqual(risk.risk_level, matrix.risk_level_id)
        self.assertEqual((risk.likelihood_value, risk.impact_value, risk.risk_level_value),
                         (probability.value, impact.value, matrix.risk_level_id.value))
        custom_level = self.env.ref('grcbit_risk_management.risk_level_1')
        matrix.risk_level_id = custom_level
        risk.invalidate_recordset(['risk_level'])
        self.assertEqual(risk.risk_level, custom_level)
        risk.impact = self.env.ref('grcbit_risk_management.impact_level_5')
        self.assertEqual(risk.risk_level, self.env.ref('grcbit_risk_management.risk_level_5'))
        matrix = self.env['inherent.risk.level'].search([
            ('probability_level_id', '=', probability.id), ('impact_level_id', '=', risk.impact.id),
        ], limit=1)
        matrix.active = False
        risk.invalidate_recordset(['risk_level'])
        self.assertFalse(risk.risk_level)
        risk.likelihood = False
        self.assertFalse(risk.risk_level)
        self.assertFalse(risk.likelihood_value)
        self.assertFalse(risk.risk_level_value)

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
            groups='base.group_user,grcbit_base.group_risk_manager',
        )
        guest = new_test_user(
            self.env, login='context_guest',
            groups='base.group_user,grcbit_base.group_risk_management',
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
