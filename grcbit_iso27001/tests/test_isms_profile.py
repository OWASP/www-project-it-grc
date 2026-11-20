from lxml import etree

from odoo.tests import Form, TransactionCase


class TestIsmsProfile(TransactionCase):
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
