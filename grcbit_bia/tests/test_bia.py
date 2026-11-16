from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase
from odoo.tests.common import new_test_user


class TestBia(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee = cls.env["hr.employee"].create({"name": "BIA owner"})
        cls.process = cls.env["business.process"].create({"process_name": "BIA process", "process_owner": cls.employee.id})
        cls.category = cls.env.ref("grcbit_bia.category_operational")
        cls.high = cls.env.ref("grcbit_risk_management.impact_level_4")
        cls.low = cls.env.ref("grcbit_risk_management.impact_level_2")

    def create_analysis(self):
        return self.env["grc.bia.analysis"].create({
            "process_id": self.process.id, "scope": "<p>Business process</p>", "analyst_id": self.employee.id,
            "approver_id": self.employee.id, "normal_capacity": 100, "minimum_capacity": 50,
            "minimum_service_description": "Minimum operations", "objectives_justification": "<p>Required recovery</p>",
            "rto_value": 2, "rto_unit": "hours", "mtpd_value": 1, "mtpd_unit": "days",
        })

    def add_matrix(self, bia):
        scenario = self.env["grc.bia.scenario"].create({"analysis_id": bia.id, "name": "Outage", "description": "<p>Outage</p>"})
        horizons = self.env["grc.bia.time.horizon"].create([
            {"analysis_id": bia.id, "value": 2, "unit": "hours"},
            {"analysis_id": bia.id, "value": 1, "unit": "days"},
        ])
        self.env["grc.bia.impact.assessment"].create([
            {"analysis_id": bia.id, "scenario_id": scenario.id, "horizon_id": horizons[0].id,
             "category_id": self.category.id, "impact_level_id": self.low.id},
            {"analysis_id": bia.id, "scenario_id": scenario.id, "horizon_id": horizons[1].id,
             "category_id": self.category.id, "impact_level_id": self.high.id},
        ])
        return scenario, horizons

    def test_analysis_approval_and_version_preserve_current(self):
        bia = self.create_analysis()
        self.assertEqual(bia.owner_id, self.employee)
        with self.assertRaises(ValidationError):
            bia.action_submit_review()
        scenario, horizons = self.add_matrix(bia)
        self.assertEqual(bia.suggested_rto_hours, 2)
        self.assertEqual(bia.suggested_mtpd_hours, 24)
        self.assertEqual(bia.maximum_impact_level_id, self.high)
        self.assertEqual(bia.maximum_impact_score, 4)
        self.assertEqual(bia.assessment_ids.sorted("horizon_hours").mapped("is_unacceptable"), [False, True])
        self.assertEqual(bia.mbco_percentage, 50)
        bia.action_start_assessment()
        bia.action_submit_review()
        bia.action_approve()
        self.assertTrue(bia.is_current)
        self.assertEqual(self.process.current_bia_id, bia)
        with self.assertRaises(UserError):
            scenario.write({"name": "Changed"})
        new = self.env["grc.bia.analysis"].browse(bia.action_create_new_version()["res_id"])
        self.assertTrue(bia.is_current)
        self.assertEqual(new.version, 2)
        self.assertEqual(len(new.assessment_ids), 2)
        self.assertEqual(new.assessment_ids.mapped("scenario_id").analysis_id, new)
        new.action_submit_review()
        new.action_approve()
        self.assertEqual(bia.state, "superseded")
        self.assertFalse(bia.is_current)
        self.assertEqual(self.process.current_bia_id, new)
        self.assertEqual(set(new.history_ids.mapped("to_state")), {"draft", "pending_review", "approved"})

    def test_matrix_requires_coverage_and_parent_consistency(self):
        bia = self.create_analysis()
        scenario, horizons = self.add_matrix(bia)
        self.env["grc.bia.impact.assessment"].search([("analysis_id", "=", bia.id), ("horizon_id", "=", horizons[0].id)]).unlink()
        with self.assertRaises(ValidationError):
            bia.action_submit_review()
        other_process = self.env["business.process"].create({"process_name": "Other process"})
        other = self.env["grc.bia.analysis"].create({
            "process_id": other_process.id, "scope": "<p>Scope</p>",
            "analyst_id": self.employee.id, "approver_id": self.employee.id,
        })
        other_horizon = self.env["grc.bia.time.horizon"].create({"analysis_id": other.id, "value": 1})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.env["grc.bia.impact.assessment"].create({
                "analysis_id": bia.id, "scenario_id": scenario.id, "horizon_id": other_horizon.id,
                "category_id": self.category.id, "impact_level_id": self.low.id,
            })

    def test_shared_impact_levels_determine_unacceptable_threshold(self):
        bia = self.create_analysis()
        self.add_matrix(bia)
        assessment = bia.assessment_ids.sorted("horizon_hours")[-1]
        self.assertEqual(assessment._fields["impact_level_id"].comodel_name, "impact.level")
        for value in range(1, 6):
            level = self.env.ref(f"grcbit_risk_management.impact_level_{value}")
            assessment.impact_level_id = level
            self.assertEqual(assessment.impact_score, value)
            self.assertEqual(assessment.is_unacceptable, value >= 4)
            self.assertEqual(bool(bia.first_unacceptable_assessment_id), value >= 4)

    def test_cannot_bypass_workflow_or_invalid_recovery(self):
        bia = self.create_analysis()
        with self.assertRaises(AccessError):
            bia.write({"state": "approved", "is_current": True})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            bia.write({"rto_value": 24, "mtpd_value": 1, "mtpd_unit": "days"})

    def test_reader_cannot_create_or_approve(self):
        user = new_test_user(self.env, login="bia_reader", groups="base.group_user,grcbit_bia.group_bia_reader")
        bia = self.create_analysis()
        with self.assertRaises(AccessError):
            bia.with_user(user).action_approve()
        with self.assertRaises(AccessError), self.cr.savepoint():
            bia.with_user(user).write({"name": "Not allowed"})

    def test_company_rules_prevent_cross_company_access(self):
        other_company = self.env["res.company"].create({"name": "Other BIA company"})
        user = new_test_user(self.env, login="bia_company_user", groups="base.group_user,grcbit_bia.group_bia_reader",
                             company_id=self.env.company.id, company_ids=[(6, 0, self.env.company.ids)])
        other_employee = self.env["hr.employee"].create({"name": "Other company owner", "company_id": other_company.id})
        other_bia = self.env["grc.bia.analysis"].with_company(other_company).create({
            "name": "Other company BIA", "process_id": self.process.id, "scope": "<p>Scope</p>",
            "company_id": other_company.id, "owner_id": other_employee.id,
            "analyst_id": other_employee.id, "approver_id": other_employee.id,
        })
        self.assertNotIn(other_bia, self.env["grc.bia.analysis"].with_user(user).search([]))

    def test_asset_links_and_inherited_actions(self):
        bia = self.create_analysis()
        system = self.env["it.inventory"].create({
            "name": "BIA IT system", "description": "IT system",
            "environment": self.env.ref("grcbit_base.it_environment_production").id,
        })
        vendor = self.env["third.party"].create({"name": "BIA vendor", "description": "Vendor"})
        attachment = self.env["ir.attachment"].create({"name": "Evidence", "datas": "dGVzdA=="})
        data = self.env["data.inventory"].create({
            "name": "BIA data", "description": "Data",
            "data_classification_id": self.env.ref("grcbit_base.data_classification_public").id,
            "attachment": [(6, 0, attachment.ids)],
        })
        self.env["grc.bia.it.relation"].create({"analysis_id": bia.id, "it_inventory_id": system.id, "role": "Hosting"})
        self.env["grc.bia.data.relation"].create({"analysis_id": bia.id, "data_inventory_id": data.id, "role": "Data"})
        self.env["grc.bia.third.party.relation"].create({"analysis_id": bia.id, "third_party_id": vendor.id, "service": "Hosting"})
        for asset in (system, data, vendor):
            self.assertEqual(asset.bia_count, 1)
            self.assertEqual(asset.action_view_bia()["domain"], [("id", "in", bia.ids)])
        self.assertEqual(self.process.bia_count, 1)
        self.assertEqual(self.process.action_view_bia()["context"]["default_process_id"], self.process.id)

    def test_form_create_and_actions_after_approval(self):
        with Form(self.env["grc.bia.analysis"], view="grcbit_bia.view_grc_bia_analysis_form") as form:
            form.name = "Form BIA"
            form.process_id = self.process
            form.scope = "<p>Form scope</p>"
            form.analyst_id = self.employee
            form.approver_id = self.employee
        self.assertEqual(form.record.owner_id, self.employee)
        bia = form.record
        bia.write({
            "normal_capacity": 100, "minimum_capacity": 50, "minimum_service_description": "Minimum",
            "objectives_justification": "<p>Recovery</p>", "rto_value": 2, "mtpd_value": 1, "mtpd_unit": "days",
        })
        self.add_matrix(bia)
        action = self.env["grc.bia.action"].create({
            "analysis_id": bia.id, "name": "Recovery improvement", "description": "<p>Improve</p>",
            "responsible_id": self.employee.id, "due_date": "2027-01-01",
        })
        bia.action_submit_review()
        bia.action_approve()
        action.action_start()
        action.action_done()
        self.assertEqual(action.state, "done")
        self.assertTrue(action.completion_date)

    def test_manager_workflow_and_approver_cannot_edit_draft(self):
        manager = new_test_user(self.env, login="bia_manager_test", groups="base.group_user,grcbit_bia.group_bia_manager")
        approver = new_test_user(self.env, login="bia_approver_test", groups="base.group_user,grcbit_bia.group_bia_approver")
        bia = self.create_analysis()
        self.add_matrix(bia)
        with self.assertRaises(AccessError):
            bia.with_user(approver).write({"name": "Not permitted"})
        bia.with_user(manager).action_submit_review()
        bia.with_user(approver).action_approve()
        self.assertEqual(bia.state, "approved")

    def test_approved_bia_is_readonly_until_manager_returns_it_to_draft(self):
        manager = new_test_user(self.env, login="bia_reset_manager", groups="base.group_user,grcbit_bia.group_bia_manager")
        analyst = new_test_user(self.env, login="bia_reset_analyst", groups="base.group_user,grcbit_bia.group_bia_analyst")
        approver = new_test_user(self.env, login="bia_reset_approver", groups="base.group_user,grcbit_bia.group_bia_approver")
        bia = self.create_analysis()
        scenario, _ = self.add_matrix(bia)
        bia.action_submit_review()
        bia.action_approve()
        self.assertEqual(self.process.current_bia_id, bia)

        with Form(bia, view="grcbit_bia.view_grc_bia_analysis_form") as form:
            for name in ("name", "next_review_date", "scope", "participant_ids", "scenario_ids", "rto_value"):
                with self.subTest(field=name):
                    self.assertTrue(form._get_modifier(name, "readonly"))
        with self.assertRaises(UserError):
            bia.with_user(manager).write({"name": "Changed"})
        with self.assertRaises(UserError):
            bia.with_user(manager).write({"next_review_date": False})
        with self.assertRaises(UserError):
            scenario.with_user(manager).write({"name": "Changed"})
        for user in (analyst, approver):
            with self.assertRaises(AccessError):
                bia.with_user(user).action_reset_draft()
        self.assertEqual(bia.state, "approved")
        bia.with_user(manager).action_reset_draft()
        self.assertEqual(bia.state, "draft")
        self.assertFalse(bia.is_current)
        self.assertFalse(bia.approval_date)
        self.assertFalse(bia.submitted_date)
        self.assertFalse(self.process.current_bia_id)
        self.assertEqual((bia.history_ids[0].from_state, bia.history_ids[0].to_state), ("approved", "draft"))
        with Form(bia, view="grcbit_bia.view_grc_bia_analysis_form") as form:
            for name in ("name", "next_review_date", "scope", "participant_ids", "scenario_ids", "rto_value"):
                with self.subTest(field=name):
                    self.assertFalse(form._get_modifier(name, "readonly"))
        with self.assertRaises(UserError):
            bia.with_user(manager).action_reset_draft()
        bia.with_user(analyst).write({"name": "Edited"})
        scenario.with_user(analyst).write({"name": "Edited scenario"})
        bia.with_user(analyst).action_submit_review()
        bia.with_user(approver).action_approve()
        self.assertEqual(self.process.current_bia_id, bia)

    def test_report_and_review_expiration(self):
        bia = self.create_analysis()
        bia.write({"analysis_date": "2019-01-01"})
        self.add_matrix(bia)
        bia.action_submit_review()
        bia.action_approve()
        html, _ = self.env["ir.actions.report"]._render_qweb_html("grcbit_bia.action_report_bia", bia.ids)
        self.assertIn(bia.code.encode(), html)
        self.assertIn(b"Outage", html)
        bia._transition("approved", next_review_date="2020-01-01")
        self.env["grc.bia.analysis"]._cron_schedule_reviews()
        self.assertEqual(bia.state, "expired")
        self.assertFalse(bia.is_current)
