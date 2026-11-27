from lxml import etree
from odoo.tests import TransactionCase


class TestConsolidatedRisk(TransactionCase):


    def test_threat_vulnerability_and_cvss_on_risk_factor(self):
        risk = self.env['risk.factor'].create({
            'name': 'Test risk',
            'consequence': 'Consequence',
            'impact_level_id': self.env['impact.level'].search([], limit=1).id,
            'probability_level_id': self.env['probability.level'].search([], limit=1).id,
            'responsible': self.env.user.id,
            'quantification': 1,
            'risk_assessment_type': 'it_system',
        })
        inventory = self.env['it.inventory'].create({
            'name': 'Risk test system',
            'description': 'Risk test system',
            'environment': self.env.ref('grcbit_base.it_environment_production').id,
        })
        cve = self.env['common.vulnerability.exposure'].create({
            'cveId': 'CVE-2026-0001',
            'it_inventory_id': inventory.id,
        })
        risk.common_vulnerability_exposure_ids = [(4, cve.id)]
        self.assertIn(cve, risk.common_vulnerability_exposure_ids)
        self.assertEqual(
            self.env['risk.factor']._fields['common_vulnerability_exposure_ids'].type,
            'many2many',
        )
        self.assertNotIn('risk.factor.vulnerability.management', self.env)
        action = cve.action_open_cve()
        self.assertEqual(action['res_model'], 'common.vulnerability.exposure')
        self.assertEqual(action['res_id'], cve.id)
        wizard = self.env['cvss.calculator'].with_context(
            active_model='risk.factor', active_id=risk.id,
        ).create({
            'version': '3.1',
            'confidentiality': 'high', 'integrity': 'high', 'availability': 'high',
        })
        wizard.action_next()
        wizard.accept_done()
        self.assertGreater(risk.score, 0)
        self.assertEqual(risk.vector, wizard.vector)
        self.assertTrue(self.env.ref('grcbit_risk_management.cvss_calculator_action'))
        risk_view = etree.fromstring(
            self.env.ref('grcbit_risk_management.cve_formview_inh').arch_db
        )
        self.assertTrue(risk_view.xpath(
            "//field[@name='common_vulnerability_exposure_ids']/list/"
            "button[@name='action_open_cve' and @type='object']"
        ))
