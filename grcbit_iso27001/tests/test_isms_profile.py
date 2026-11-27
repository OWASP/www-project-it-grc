from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from lxml import etree

from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase


class TestIsmsProfile(TransactionCase):
    def test_statement_applicability_count_must_be_nonnegative(self):
        category = self.env['control.category'].create({
            'id_control_category': 'negative-count-test',
            'name': 'Negative Count Test',
        })
        category.statement_applicability_count = 0
        self.assertEqual(category.statement_applicability_count, 0)
        with self.assertRaisesRegex(ValidationError, "Statement Applicability Count"):
            category.statement_applicability_count = -1

    def test_scope_is_added_by_iso_and_relations_are_preserved(self):
        base_arch = etree.fromstring(self.env.ref(
            'grcbit_risk_management.organizational_profile_form').arch_db)
        self.assertFalse(base_arch.xpath("//page[@name='related_assets']"))
        location = self.env['physical.location'].create({
            'name': 'ISMS scope location', 'description': 'Site',
        })
        profile = self.env['organizational.profile'].create({
            'name': 'Scope profile', 'physical_location_ids': [(4, location.id)],
        })
        self.assertEqual(profile.physical_location_ids, location)
        arch, _view = profile._get_view(
            self.env.ref('grcbit_risk_management.organizational_profile_form').id, 'form',
        )
        self.assertEqual(
            set(arch.xpath("//page[@name='related_assets']//field/@name")),
            {'it_asset_ids', 'process_ids', 'third_party_ids', 'data_inventory_ids',
             'physical_location_ids'},
        )
        self.assertEqual(
            self.env['organizational.profile']._fields['physical_location_ids'].relation,
            'org_profile_physical_location_rel',
        )
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_iso27001')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang, label in (('en_US', 'IT Assets'), ('es_ES', 'Activos TI'), ('es_MX', 'Activos TI')):
            fields = profile.with_context(lang=lang).fields_get(['it_asset_ids'])
            self.assertEqual(fields['it_asset_ids']['string'], label)

    def test_kpi_periodicity_choices(self):
        profile = self.env['organizational.profile'].create({'name': 'KPI scope'})
        kpi = self.env['isms.kpi'].create({'profile_id': profile.id, 'name': 'KPI'})
        values = {'Monthly', 'Bi-monthly', 'Quarterly', 'Tri-annual', 'Semi-annual', 'Annual'}
        self.assertEqual({value for value, _label in kpi._fields['periodicity'].selection}, values)
        for value in values:
            kpi.periodicity = value
            self.assertEqual(kpi.periodicity, value)

    def test_kpi_can_link_multiple_company_objectives(self):
        profile = self.env['organizational.profile'].create({'name': 'KPI scope'})
        objectives = self.env['company.objective'].create([
            {'objective_name': 'First objective'},
            {'objective_name': 'Second objective'},
        ])
        kpi = self.env['isms.kpi'].create({
            'profile_id': profile.id, 'name': 'KPI',
            'company_objective_ids': [(6, 0, objectives.ids)],
        })
        kpi.invalidate_recordset(['company_objective_ids'])
        self.assertEqual(kpi.company_objective_ids, objectives)
        arch, _view = profile._get_view(
            self.env.ref('grcbit_risk_management.organizational_profile_form').id, 'form',
        )
        node = arch.xpath("//field[@name='isms_kpi_ids']")[0]
        for path in ('./list', './form'):
            self.assertEqual(node.xpath(path + "//field[@name='company_objective_ids']/@widget"), ['many2many_tags'])

    def test_raci_and_kpi_are_linked_to_profile_and_have_detail_views(self):
        employee = self.env.user
        self.assertEqual(self.env['isms.kpi']._fields['responsible'].comodel_name, 'res.users')
        self.assertEqual(self.env['data.inventory']._fields['owner'].comodel_name, 'res.users')
        profile = self.env['organizational.profile'].create({'name': 'ISMS profile'})
        raci = self.env['isms.raci'].create({
            'profile_id': profile.id, 'responsible': 'ISMS responsible',
            'role': 'Responsible', 'description': 'Oversight',
        })
        kpi = self.env['isms.kpi'].create({
            'profile_id': profile.id, 'name': 'Incident response',
            'responsible': employee.id, 'formula': 'Resolved / total',
            'purpose': 'Measure response', 'target': '90%', 'periodicity': 'Monthly',
        })
        self.assertEqual(profile.isms_raci_ids, raci)
        self.assertEqual(profile.isms_kpi_ids, kpi)
        arch, _view = profile._get_view(
            self.env.ref('grcbit_risk_management.organizational_profile_form').id, 'form',
        )
        for field in ('isms_raci_ids', 'isms_kpi_ids'):
            node = arch.xpath("//field[@name='%s']" % field)[0]
            self.assertEqual(node.xpath('./list/@open_form_view'), ['1'])
            self.assertTrue(node.xpath('./form'))
            self.assertIn('obsolete', node.get('readonly'))
        profile.write({'state': 'approved'})
        with Form(profile, view='grcbit_risk_management.organizational_profile_form') as form:
            with self.assertRaises(AssertionError):
                form.name = 'Edited'

    def test_raci_assignments_allow_multiple_fixed_choices(self):
        profile = self.env['organizational.profile'].create({'name': 'RACI profile'})
        assignments = self.env['isms.raci.assignment'].search([])
        self.assertEqual(
            set(assignments.mapped('name')),
            {'Responsible (R)', 'Accountable (A)', 'Consulted (C)', 'Informed (I)'},
        )
        raci = self.env['isms.raci'].create({
            'profile_id': profile.id,
            'responsible': 'External team',
            'role': 'Incident response',
            'raci_assignment_ids': [(6, 0, assignments.ids)],
        })
        raci.invalidate_recordset(['responsible', 'raci_assignment_ids'])
        self.assertEqual(raci.responsible, 'External team')
        self.assertEqual(raci.raci_assignment_ids, assignments)
        arch, _view = profile._get_view(
            self.env.ref('grcbit_risk_management.organizational_profile_form').id, 'form',
        )
        node = arch.xpath("//field[@name='isms_raci_ids']")[0]
        self.assertEqual(node.xpath("./list/field[@name='raci_assignment_ids']/@widget"), ['many2many_tags'])
        self.assertEqual(node.xpath("./form//field[@name='raci_assignment_ids']/@widget"), ['many2many_checkboxes'])

    def test_raci_responsible_migration_preserves_employee_names(self):
        path = Path(__file__).resolve().parents[1] / 'migrations/19.0.1.0.14/pre-migration.py'
        spec = spec_from_file_location('isms_raci_migration', path)
        migration = module_from_spec(spec)
        spec.loader.exec_module(migration)
        cr = self.env.cr
        cr.execute("CREATE TEMP TABLE hr_employee (id integer PRIMARY KEY, name varchar) ON COMMIT DROP")
        cr.execute("""
            CREATE TEMP TABLE isms_raci (
                id integer PRIMARY KEY,
                responsible integer NOT NULL REFERENCES hr_employee (id)
            ) ON COMMIT DROP
        """)
        try:
            cr.execute("INSERT INTO hr_employee VALUES (1, 'Risk owner'), (2, 'External adviser')")
            cr.execute("INSERT INTO isms_raci VALUES (1, 1), (2, 2)")
            migration.migrate(cr, '19.0.1.0.13')
            migration.migrate(cr, '19.0.1.0.13')
            cr.execute("SELECT id, responsible FROM isms_raci ORDER BY id")
            self.assertEqual(cr.fetchall(), [(1, 'Risk owner'), (2, 'External adviser')])
        finally:
            cr.execute("DROP TABLE pg_temp.isms_raci, pg_temp.hr_employee")
