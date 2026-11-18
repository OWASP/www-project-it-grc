from odoo.tests import TransactionCase


class TestConsolidatedRisk(TransactionCase):
    def test_threat_vulnerability_and_cvss_on_risk_factor(self):
        source = self.env['taxonomy.threat.resource'].create({'type_threat_source': 'Test source'})
        risk = self.env['risk.factor'].create({
            'name': 'Test risk',
            'consequence': 'Consequence',
            'impact_level_id': self.env['impact.level'].search([], limit=1).id,
            'probability_level_id': self.env['probability.level'].search([], limit=1).id,
            'responsible': self.env['hr.employee'].create({'name': 'Test owner'}).id,
            'quantification': 1,
            'risk_assessment_type': 'it_system',
            'taxonomy_threat_ids': source.id,
            'threat_source_type': 'adversarial',
        })
        component = self.env['it.components'].create({'name': 'Risk test component'})
        cve = self.env['common.vulnerability.exposure'].create({
            'cveId': 'CVE-2026-0001',
            'it_component_id': component.id,
        })
        vulnerability = self.env['risk.factor.vulnerability.management'].create({
            'risk_factor_id': risk.id,
            'cve_id': cve.id,
            'vulnerability_name': 'Test vulnerability',
        })
        self.assertEqual(risk.taxonomy_threat_ids, source)
        self.assertIn(vulnerability, risk.common_vulnerability_exposure_ids)
        wizard = self.env['cvss.calculator'].with_context(
            active_model='risk.factor', active_id=risk.id,
        ).create({'confidentiality': 'high', 'integrity': 'high', 'availability': 'high'})
        wizard.accept_done()
        self.assertGreater(risk.score, 0)
        self.assertEqual(risk.vector, wizard.vector)
        self.assertTrue(self.env.ref('grcbit_risk_management.cvss_calculator_action'))
        self.assertTrue(self.env.ref('grcbit_risk_management.cve_formview_inh'))
        self.assertTrue(self.env.ref('grcbit_risk_management.threas_risk_factor_formview_inh'))
