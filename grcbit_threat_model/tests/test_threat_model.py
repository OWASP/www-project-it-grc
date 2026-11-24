# -*- coding: utf-8 -*-
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase
from odoo.tools import file_open
from odoo.tools.translate import PoFileReader
from lxml import etree


CATALOG_MODELS = (
    "grcbit.threat.applicability",
    "grcbit.threat.framework",
    "grcbit.threat.reference",
    "grcbit.threat.component",
    "grcbit.threat.source",
    "grcbit.threat.event",
    "grcbit.threat.scenario",
    "grcbit.threat.scenario.step",
)


class TestThreatModel(TransactionCase):
    def test_seed_catalog_and_internal_relations(self):
        expected_counts = (5, 10, 99, 18, 7, 107, 24, 97)
        for model_name, expected_count in zip(CATALOG_MODELS, expected_counts):
            model = self.env[model_name]
            self.assertEqual(model.search_count([]), expected_count)
            for field in model._fields.values():
                if field.name in {
                    "id",
                    "display_name",
                    "__last_update",
                    "create_uid",
                    "create_date",
                    "write_uid",
                    "write_date",
                }:
                    continue
                if field.type in ("many2one", "one2many", "many2many", "reference"):
                    self.assertTrue(
                        field.comodel_name.startswith("grcbit.threat."),
                        "%s.%s has an external relation" % (model_name, field.name),
                    )

    def test_risk_factor_integration_is_limited_and_maps_process(self):
        model = self.env["risk.factor"]
        self.assertEqual(
            model._fields["threat_event_ids"].comodel_name, "grcbit.threat.event"
        )
        self.assertEqual(
            model._fields["threat_scenario_ids"].comodel_name,
            "grcbit.threat.scenario",
        )
        self.assertEqual(
            model._fields["risk_assessment_type"].selection,
            [
                ("it_system", "IT System"),
                ("process", "Process"),
                ("vendor", "Vendor"),
                ("physical_location", "Physical Location"),
                ("ai_system", "AI System"),
            ],
        )
        self.assertTrue(
            self.env["grcbit.threat.applicability"].search([
                ("code", "=", "physical_location"),
            ])
        )

        risk = model.new({"risk_assessment_type": "process"})
        self.assertEqual(risk.threat_applicability_code, "processes")
        risk.risk_assessment_type = "ai_system"
        self.assertEqual(risk.threat_applicability_code, "ai_system")
        risk.risk_assessment_type = "physical_location"
        self.assertEqual(risk.threat_applicability_code, "physical_location")

    def test_risk_factor_rejects_non_applicable_catalog_entries(self):
        event = self.env.ref("grcbit_threat_model.event_ai_adv_001")
        risk = self.env["risk.factor"].new({
            "risk_assessment_type": "process",
            "threat_event_ids": [(6, 0, event.ids)],
        })
        with self.assertRaises(ValidationError):
            risk._check_threat_catalog_applicability()

    def test_only_the_two_internal_catalog_relations_are_added(self):
        risk_fields = self.env["risk.factor"]._fields
        self.assertEqual(
            risk_fields["threat_event_ids"].comodel_name, "grcbit.threat.event"
        )
        self.assertEqual(
            risk_fields["threat_scenario_ids"].comodel_name,
            "grcbit.threat.scenario",
        )
        self.assertTrue(risk_fields["threat_event_ids"].help)
        self.assertTrue(risk_fields["threat_scenario_ids"].help)
        self.assertTrue(risk_fields["threat_applicability_code"].help)
        self.assertTrue(risk_fields["risk_assessment_type"].help)

    def test_every_catalog_field_has_help(self):
        for model_name in CATALOG_MODELS:
            for field_name, field in self.env[model_name]._fields.items():
                if field_name in {
                    "id",
                    "display_name",
                    "__last_update",
                    "create_uid",
                    "create_date",
                    "write_uid",
                    "write_date",
                }:
                    continue
                self.assertTrue(
                    field.help,
                    "%s.%s is missing field help" % (model_name, field_name),
                )

    def test_catalog_access_is_read_only(self):
        for model_name in CATALOG_MODELS:
            access = self.env["ir.model.access"].search([
                ("model_id.model", "=", model_name),
                ("group_id", "=", self.env.ref("base.group_user").id),
            ])
            self.assertTrue(access)
            self.assertTrue(all(record.perm_read for record in access))
            self.assertFalse(any(
                record.perm_write or record.perm_create or record.perm_unlink
                for record in access
            ))

    def test_views_and_actions_are_internal_and_read_only(self):
        for model_name in CATALOG_MODELS:
            views = self.env["ir.ui.view"].search([
                ("model", "=", model_name),
                ("type", "in", ("list", "form")),
            ])
            self.assertEqual(set(views.mapped("type")), {"list", "form"})
            for view in views:
                self.assertIn('create="0"', view.arch_db)
                self.assertIn('edit="0"', view.arch_db)
                self.assertIn('delete="0"', view.arch_db)

        actions = self.env["ir.actions.act_window"].search([
            ("id", "in", self.env["ir.model.data"].search([
                ("module", "=", "grcbit_threat_model"),
                ("model", "=", "ir.actions.act_window"),
            ]).mapped("res_id")),
        ])
        self.assertTrue(actions)
        self.assertTrue(all(
            action.res_model.startswith("grcbit.threat.") for action in actions
        ))

    def test_spanish_translations_are_importable(self):
        with file_open("grcbit_threat_model/i18n/es.po", "rb") as source:
            rows = list(PoFileReader(source))
        self.assertTrue(any(
            row["type"] == "model_terms"
            and row["src"] == "Threat Model Catalog"
            and row["value"] == "Catálogo de modelos de amenazas"
            for row in rows
        ))

    def test_threat_model_tab_contains_editor_and_catalog(self):
        view = self.env["risk.factor"].get_view(
            self.env.ref("grcbit_risk_management.risk_factor_form").id, "form"
        )
        arch = etree.fromstring(view["arch"])
        pages = arch.xpath("//page[@name='threat_model']")
        self.assertEqual(len(pages), 1)
        self.assertFalse(pages[0].get("invisible"))
        self.assertEqual(len(pages[0].xpath("./field[@name='threat_model']")), 1)
        groups = pages[0].xpath("./group[field[@name='threat_event_ids'] and field[@name='threat_scenario_ids']]")
        self.assertEqual(len(groups), 1)
        self.assertIn("risk_assessment_type not in", groups[0].get("invisible"))
