# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase


class TestThreatModel(TransactionCase):
    def test_seed_catalog_and_risk_factor_compatibility(self):
        self.assertEqual(self.env["grcbit.threat.applicability"].search_count([]), 4)
        self.assertEqual(self.env["grcbit.threat.component"].search_count([]), 18)
        self.assertTrue(self.env["grcbit.threat.event"].search([("code", "=", "AI-ADV-001")]))
        self.assertTrue(self.env["grcbit.threat.scenario"].search([("code", "=", "AI-SCN-001")]))

        source = self.env["taxonomy.threat.resource"].create(
            {"type_threat_source": "Test source"}
        )
        risk = self.env["risk.factor"].create({
            "name": "Threat model compatibility test",
            "consequence": "Test consequence",
            "impact_level_id": self.env["impact.level"].search([], limit=1).id,
            "probability_level_id": self.env["probability.level"].search([], limit=1).id,
            "responsible": self.env["hr.employee"].create({"name": "Test owner"}).id,
            "quantification": 1,
            "risk_assessment_type": "process",
            "taxonomy_threat_ids": source.id,
        })
        self.assertEqual(risk.threat_applicability_code, "processes")
        self.assertEqual(risk.taxonomy_threat_ids, source)
