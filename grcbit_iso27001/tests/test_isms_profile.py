from lxml import etree

from odoo.tests import Form, TransactionCase


class TestIsmsProfile(TransactionCase):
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

    def test_raci_and_kpi_are_linked_to_profile_and_have_detail_views(self):
        employee = self.env['hr.employee'].create({'name': 'ISMS responsible'})
        profile = self.env['organizational.profile'].create({'name': 'ISMS profile'})
        raci = self.env['isms.raci'].create({
            'profile_id': profile.id, 'responsible': employee.id,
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
