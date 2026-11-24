from lxml import etree

from odoo.exceptions import UserError
from odoo.tests import Form, TransactionCase


class TestCVSSCalculator(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not cls.env.user.employee_id:
            cls.env['hr.employee'].create({'name': 'CVSS approver', 'user_id': cls.env.uid})
        cls.risk = cls.env['risk.factor'].create({
            'name': 'CVSS risk', 'consequence': 'Consequence',
            'impact_level_id': cls.env['impact.level'].search([], limit=1).id,
            'probability_level_id': cls.env['probability.level'].search([], limit=1).id,
            'responsible': cls.env['hr.employee'].create({'name': 'CVSS owner'}).id,
            'quantification': 1, 'risk_assessment_type': 'it_system',
        })

    def _wizard(self, values):
        return self.env['cvss.calculator'].with_context(
            active_model='risk.factor', active_id=self.risk.id,
        ).create(values)

    def test_cvss3_and_cvss4_vectors_scores_and_save(self):
        cases = [
            ({
                'version': '3.1', 'confidentiality': 'high',
                'integrity': 'high', 'availability': 'high',
            }, 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H', 9.8),
            ({
                'version': '4.0', 'vulnerable_confidentiality': 'high',
                'vulnerable_integrity': 'high', 'vulnerable_availability': 'high',
                'subsequent_confidentiality': 'high', 'subsequent_integrity': 'high',
                'subsequent_availability': 'high',
            }, 'CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H', 10.0),
            ({
                'version': '4.0', 'attack_requirements': 'present',
                'user_interaction_v4': 'active',
            }, 'CVSS:4.0/AV:N/AC:L/AT:P/PR:N/UI:A/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N', 0.0),
            ({
                'version': '4.0', 'user_interaction_v4': 'passive',
                'vulnerable_confidentiality': 'high', 'vulnerable_integrity': 'low',
            }, 'CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:P/VC:H/VI:L/VA:N/SC:N/SI:N/SA:N', 7.1),
        ]
        for values, expected_vector, expected_score in cases:
            with self.subTest(version=values['version'], score=expected_score):
                wizard = self._wizard(values)
                self.assertEqual(wizard.step, 'version')
                self.assertEqual(wizard.action_next()['res_id'], wizard.id)
                self.assertEqual(wizard.step, 'metrics')
                self.assertEqual(wizard.vector, expected_vector)
                self.assertEqual(wizard.score, expected_score)
                self.assertEqual(wizard.accept_done()['type'], 'ir.actions.act_window_close')
                self.assertEqual(self.risk.vector, expected_vector)
                self.assertEqual(self.risk.score, expected_score)

    def test_change_version_recalculates_metrics(self):
        wizard = self._wizard({
            'version': '3.1', 'confidentiality': 'high',
            'integrity': 'high', 'availability': 'high',
        })
        wizard.action_next()
        wizard.action_back()
        wizard.version = '4.0'
        wizard.action_next()
        self.assertEqual(wizard.score, 0.0)
        self.assertTrue(wizard.vector.startswith('CVSS:4.0/'))
        self.assertNotIn('/S:', wizard.vector)
        self.assertIn('/VC:N/', wizard.vector)

    def test_incomplete_or_approved_cannot_be_saved(self):
        wizard = self._wizard({})
        with self.assertRaises(UserError):
            wizard.action_next()
        wizard = self._wizard({'version': '4.0'})
        with self.assertRaises(UserError):
            wizard.accept_done()
        wizard.action_next()
        wizard.user_interaction_v4 = False
        self.assertFalse(wizard.vector)
        with self.assertRaises(UserError):
            wizard.accept_done()
        wizard.user_interaction_v4 = 'passive'
        self.risk.write({'state': 'approved'})
        with self.assertRaises(UserError):
            wizard.accept_done()
        self.assertFalse(self.risk.vector)

    def test_wizard_requires_matching_risk_context(self):
        wizard = self._wizard({'version': '3.1'})
        wizard.action_next()
        for context in (
            {'active_model': 'risk.factor', 'active_id': self.risk.id + 100000},
            {'active_model': 'it.inventory', 'active_id': self.risk.id},
        ):
            with self.subTest(context=context), self.assertRaises(UserError):
                wizard.with_context(**context).accept_done()
        wizard.risk_factor_id = False
        with self.assertRaises(UserError):
            wizard.with_context(active_id=False).accept_done()

    def test_version_selection_and_metric_views(self):
        form_view = self.env.ref('grcbit_risk_management.cvss_calculator_form')
        arch = etree.fromstring(form_view.arch_db)
        self.assertTrue(arch.xpath("//group[@invisible=\"step != 'version'\"]/field[@name='version']"))
        self.assertTrue(arch.xpath("//button[@name='action_next' and @invisible=\"step != 'version'\"]"))
        self.assertTrue(arch.xpath("//button[@name='accept_done' and @invisible=\"step != 'metrics'\"]"))
        for field in ('attack_requirements', 'user_interaction_v4', 'vulnerable_confidentiality',
                      'vulnerable_integrity', 'vulnerable_availability', 'subsequent_confidentiality',
                      'subsequent_integrity', 'subsequent_availability'):
            self.assertTrue(arch.xpath(
                "//field[@name='%s' and @invisible=\"version != '4.0'\" and @required=\"version == '4.0'\"]" % field
            ))
        with Form(self.env['cvss.calculator'].with_context(
            active_model='risk.factor', active_id=self.risk.id,
        ), view=form_view) as form:
            form.version = '4.0'
