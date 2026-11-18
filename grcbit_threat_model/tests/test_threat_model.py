# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase
from odoo.tools import file_open
from odoo.tools.translate import PoFileReader


class TestThreatModel(TransactionCase):
    def test_spanish_translations_are_importable(self):
        with file_open("grcbit_threat_model/i18n/es.po", "rb") as source:
            rows = list(PoFileReader(source))
        self.assertTrue(any(
            row["type"] == "model_terms"
            and row["imd_name"] == "threat_risk_factor_formview_inh"
            and row["src"] == "Threat Model"
            and row["value"] == "Modelo de amenazas"
            for row in rows
        ))

    def test_legacy_threat_access_loaded(self):
        access = self.env.ref(
            "grcbit_threat_model.access_taxonomy_threat_resource_group_risk_management"
        )
        self.assertEqual(access.model_id.model, "taxonomy.threat.resource")
        self.assertEqual(access.group_id, self.env.ref("grcbit_base.group_risk_management"))
        self.assertTrue(access.perm_read and access.perm_write and access.perm_create)

    def test_seed_catalog_and_risk_factor_compatibility(self):
        self.assertEqual(self.env["grcbit.threat.applicability"].search_count([]), 4)
        self.assertEqual(self.env["grcbit.threat.component"].search_count([]), 18)
        self.assertEqual(self.env["grcbit.threat.framework"].search_count([]), 10)
        self.assertEqual(self.env["grcbit.threat.reference"].search_count([]), 99)
        self.assertEqual(self.env["grcbit.threat.source"].search_count([]), 7)
        self.assertEqual(self.env["grcbit.threat.event"].search_count([]), 107)
        self.assertEqual(self.env["grcbit.threat.scenario"].search_count([]), 24)
        self.assertEqual(self.env["grcbit.threat.scenario.step"].search_count([]), 97)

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
