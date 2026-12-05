from lxml import etree
from psycopg2 import IntegrityError
from unittest.mock import patch
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestAiArchitecture(TransactionCase):
    def test_responsibility_fields_use_users(self):
        for model, field_names in (
            ("ai.system", ("owner_id", "technical_owner")),
            ("ai.system.it.component", ("responsible",)),
            ("ai.agent", ("owner_id", "technical_owner_id")),
            ("mcp.server", ("owner_id",)),
        ):
            for name in field_names:
                with self.subTest(model=model, field=name):
                    self.assertEqual(self.env[model]._fields[name].comodel_name, "res.users")

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.system = cls.env["ai.system"].create({"name": "Architecture Test System"})

    def test_system_is_the_pivot_for_assets(self):
        application = self.env["ai.application"].create({"name": "Application"})
        agent = self.env["ai.agent"].create({"name": "Agent"})
        llm = self.env["llm.model"].create({"name": "Model"})
        self.system.write({
            "application_line_ids": [(0, 0, {"application_id": application.id, "description": "Support UI"})],
            "agent_line_ids": [(0, 0, {"ai_agent_id": agent.id, "function": "Support"})],
        })
        self.assertEqual(self.system.application_line_ids.application_id, application)
        self.assertEqual(self.system.application_line_ids.description, "Support UI")
        self.assertEqual(self.system.agent_line_ids.ai_agent_id, agent)
        self.assertEqual(self.system.agent_line_ids.function, "Support")
        self.assertNotIn("knowledge_source_ids", self.system._fields)
        agent.write({
            "llm_model_line_ids": [(0, 0, {
                "llm_model_id": llm.id,
                "description": "Used for support responses",
            })],
        })
        self.assertEqual(agent.llm_model_line_ids.llm_model_id, llm)
        self.assertEqual(agent.llm_model_line_ids.description, "Used for support responses")
        self.assertEqual(self.env["ai.agent"]._fields["llm_model_line_ids"].type, "one2many")
        self.assertEqual(self.env["ai.agent"]._fields["integration_ids"].type, "one2many")
        for model, names in {
            "ai.application": ("ai_system_id", "ai_host_id", "agent_ids"),
            "ai.agent": ("ai_system_id", "ai_host_id", "application_ids"),
            "ai.integration": (
                "ai_system_id", "ai_application_id", "ai_agent_id", "business_process_ids",
                "company_id", "third_party_id", "enabled", "allowed_tool_ids",
                "connection_type", "trust_level", "management_scope", "allow_read",
                "allow_write", "allow_delete", "allow_execute", "allow_export",
                "allowed_tools", "blocked_tools", "tool_allowlist_enforced",
                "sensitive_data_access", "cross_boundary_access", "credentials_stored_locally",
                "secrets_manager_used", "logging_enabled", "last_review_date",
                "approved_by_id", "approval_date", "data_classification_id",
                "authentication_method",
            ),
            "mcp.server": ("ai_host_ids", "ai_host_connection_ids"),
        }.items():
            for name in names:
                self.assertNotIn(name, self.env[model]._fields)
        self.assertNotIn("ai.agent.mcp.connection", self.env)
        self.assertNotIn("ai.host", self.env)

    def test_mcp_scan_metrics_must_be_nonnegative(self):
        server = self.env["mcp.server"].create({"name": "Metrics validation server"})
        with self.assertRaisesRegex(ValidationError, "Server Counts and Risk Score"):
            server.write({"tools_count": -1})
        with self.assertRaisesRegex(ValidationError, "Scan Counts and Risk Score"):
            self.env["mcp.server.scan"].create({
                "server_id": server.id,
                "risk_score": -1,
            })

    def test_use_case_risk_and_data_inventory(self):
        process = self.env["business.process"].create({"process_name": "Support"})
        data = self.env["data.inventory"].create({
            "name": "Support data", "description": "Support",
            "data_classification_id": self.env.ref("grcbit_base.data_classification_public").id,
        })
        risk = self.env.ref("grcbit_risk_management.risk_level_1")
        use_case = self.env["ai.use.case"].create({
            "name": "Support Assistant", "description": "Help users",
            "business_process_ids": [(4, process.id)],
            "risk_id": risk.id, "data_inventory_ids": [(4, data.id)],
        })
        self.system.write({"use_case_ids": [(4, use_case.id)]})
        self.assertEqual(self.system.use_case_ids.business_process_ids, process)
        self.assertEqual(use_case.risk_id, risk)
        self.assertEqual(use_case.risk_value, risk.value)
        self.assertEqual(use_case.data_inventory_ids, data)
        user = new_test_user(self.env, login="ai_use_case_risk_user", groups="base.group_user,grcbit_ai.group_ai")
        self.assertIn(risk, self.env["risk.level"].with_user(user).search([]))
        self.assertEqual(use_case.with_user(user).risk_id.name, risk.name)
        self.assertNotIn("ai_host_id", use_case._fields)
        self.assertIn("it_component_ids", self.system._fields)
        self.assertNotIn("it_inventory_line_ids", self.system._fields)
        self.assertNotIn("user_qty", self.system._fields)

    def test_system_fields(self):
        employee = self.env.user
        environment = self.env.ref("grcbit_base.it_environment_production")
        self.system.write({
            "owner_id": employee.id, "technical_owner": employee.id,
            "purpose": "Assist support staff", "it_environment_id": environment.id,
        })
        self.assertEqual(self.system._fields["owner_id"].string, "Business Owner")
        self.assertEqual(self.system.technical_owner, employee)
        self.assertEqual(self.system.purpose, "Assist support staff")
        self.assertEqual(self.system.it_environment_id, environment)
        for field in (
            "third_party_id", "criticality", "host_ids", "integration_ids",
            "llm_model_ids", "mcp_server_ids", "mcp_tool_ids",
            "mcp_client_capability_ids", "ai_app_ids", "it_inventory_ids",
        ):
            self.assertNotIn(field, self.system._fields)

    def test_system_field_translations(self):
        for lang in ("es_ES", "es_MX"):
            self.env["res.lang"]._activate_lang(lang)
        self.env["ir.module.module"]._get("grcbit_ai")._update_translations(
            ["es_ES", "es_MX"], overwrite=True,
        )
        self.env.invalidate_all()
        expected = {
            "owner_id": "Responsable Negocio",
            "technical_owner": "Responsable Técnico",
            "purpose": "Objetivo",
            "it_environment_id": "Entorno",
        }
        for lang in ("es_ES", "es_MX"):
            labels = self.env["ai.system"].with_context(lang=lang).fields_get(list(expected))
            for name, value in expected.items():
                with self.subTest(lang=lang, field=name):
                    self.assertEqual(labels[name]["string"], value)

    def test_requested_ai_field_labels_in_english_and_spanish(self):
        for lang in ("es_ES", "es_MX"):
            self.env["res.lang"]._activate_lang(lang)
        self.env["ir.module.module"]._get("grcbit_ai")._update_translations(
            ["es_ES", "es_MX"], overwrite=True,
        )
        expected = {
            "mcp.server.tool": ("name", "MCP Tool", "Herramienta MCP"),
            "mcp.server": ("name", "MCP Server", "Servidor MCP"),
            "ai.knowledge.source": ("name", "AI Knowledge Source", "Fuente Conocimiento IA"),
            "ai.integration": ("name", "AI Integration", "Integración IA"),
            "llm.model": ("name", "LLM Model", "Modelo LLM"),
            "ai.agent": ("name", "AI Agent", "Agente IA"),
            "ai.application": ("name", "AI Application", "Aplicación IA"),
            "ai.system": ("name", "AI System", "Sistema IA"),
        }
        for model, (field, english, spanish) in expected.items():
            with self.subTest(model=model):
                self.assertEqual(
                    self.env[model].with_context(lang="en_US").fields_get([field])[field]["string"],
                    english,
                )
                for lang in ("es_ES", "es_MX"):
                    self.assertEqual(
                        self.env[model].with_context(lang=lang).fields_get([field])[field]["string"],
                        spanish,
                    )


    def test_application_links_respect_system_company(self):
        other_company = self.env["res.company"].create({"name": "Other inventory company"})
        other_system = self.env["ai.system"].create({
            "name": "Other system", "company_id": other_company.id,
        })
        application = self.env["ai.application"].create({"name": "Shared application"})
        line = self.env["ai.system.application"].create({
            "system_id": other_system.id, "application_id": application.id,
        })
        user = new_test_user(
            self.env, login="ai_inventory_company_user",
            groups="base.group_user,grcbit_ai.group_ai",
            company_id=self.system.company_id.id,
            company_ids=[(6, 0, self.system.company_id.ids)],
        )
        with self.assertRaises(AccessError):
            line.with_user(user).read(["description"])
        other_application = self.env["ai.application"].create({"name": "Other application"})
        with self.assertRaises(AccessError), self.cr.savepoint():
            self.env["ai.system.application"].with_user(user).create({
                "system_id": other_system.id, "application_id": other_application.id,
            })
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["ai.system.application"].create({
                "system_id": other_system.id, "application_id": application.id,
            })

    def test_shared_agent_and_company_specific_assets(self):
        agent = self.env["ai.agent"].create({"name": "Shared agent"})
        self.assertNotIn("company_id", agent._fields)
        other_company = self.env["res.company"].create({"name": "Other AI company"})
        other_system = self.env["ai.system"].create({
            "name": "Other company system", "company_id": other_company.id,
        })
        self.system.agent_line_ids = [(0, 0, {"ai_agent_id": agent.id})]
        other_system.agent_line_ids = [(0, 0, {"ai_agent_id": agent.id})]
        self.assertIn(agent, self.system.agent_line_ids.ai_agent_id & other_system.agent_line_ids.ai_agent_id)
        application = self.env["ai.application"].create({"name": "Shared application"})
        self.system.application_line_ids = [(0, 0, {"application_id": application.id, "description": "First"})]
        other_system.application_line_ids = [(0, 0, {"application_id": application.id, "description": "Second"})]
        self.assertEqual(self.system.application_line_ids.application_id, other_system.application_line_ids.application_id)
        self.assertEqual(other_system.application_line_ids.description, "Second")

    def test_application_fields_defaults_and_constraints(self):
        application = self.env["ai.application"].create({"name": "Governed application"})
        self.assertEqual(
            (application.status, application.application_type, application.interaction_mode,
             application.user_scope, application.access_channel, application.authentication_type),
            ("planned", "web_application", "conversational", "internal_team", "browser", "unknown"),
        )
        self.assertTrue(application.user_authorization_enforced)
        self.assertTrue(application.ai_disclosure_enabled)
        self.assertTrue(application.output_review_supported)
        for field in ("active", "company_id", "owner_id", "purpose", "business_process_line_ids",
                      "knowledge_source_ids"):
            self.assertNotIn(field, application._fields)
        self.assertNotIn("ai.application.business.process", self.env)
        invalid = (
            {"estimated_user_count": -1},
            {"conversation_retention_days": -1},
            {"application_type": "other"},
            {"authentication_type": "anonymous"},
            {"anonymous_access": True},
            {"supported_file_types": "PDF"},
            {"conversation_retention_days": 1},
            {"user_can_delete_history": True},
        )
        for values in invalid:
            with self.subTest(values=values), self.assertRaises(ValidationError), self.cr.savepoint():
                application.write(values)
        application.write({
            "application_type": "other", "application_type_description": "Custom",
            "public_access": True, "anonymous_access": True, "authentication_type": "anonymous",
            "file_upload_enabled": True, "supported_file_types": "PDF",
            "conversation_history_enabled": True, "conversation_retention_days": 30,
            "user_can_delete_history": True,
        })
        self.assertEqual(application.conversation_retention_days, 30)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            application.file_upload_enabled = False
        with self.assertRaises(ValidationError), self.cr.savepoint():
            application.conversation_history_enabled = False

    def test_system_agent_links_enforce_uniqueness_and_company(self):
        agent = self.env["ai.agent"].create({"name": "Linked agent"})
        line = self.env["ai.system.agent"].create({
            "system_id": self.system.id, "ai_agent_id": agent.id, "function": "Support",
        })
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["ai.system.agent"].create({"system_id": self.system.id, "ai_agent_id": agent.id})
        other_company = self.env["res.company"].create({"name": "Agent company"})
        other_system = self.env["ai.system"].create({"name": "Other system", "company_id": other_company.id})
        other_line = self.env["ai.system.agent"].create({"system_id": other_system.id, "ai_agent_id": agent.id})
        user = new_test_user(
            self.env, login="ai_agent_company_user",
            groups="base.group_user,grcbit_ai.group_ai",
            company_id=self.system.company_id.id,
            company_ids=[(6, 0, self.system.company_id.ids)],
        )
        self.assertEqual(line.with_user(user).function, "Support")
        with self.assertRaises(AccessError):
            other_line.with_user(user).read(["function"])
        other_agent = self.env["ai.agent"].create({"name": "Other agent"})
        with self.assertRaises(AccessError), self.cr.savepoint():
            self.env["ai.system.agent"].with_user(user).create({
                "system_id": other_system.id, "ai_agent_id": other_agent.id,
            })

    def test_application_form_includes_all_governance_fields(self):
        arch = etree.fromstring(self.env.ref("grcbit_ai.ai_application_view_form").arch_db)
        expected = (
            "name", "description", "status", "application_type", "application_type_description",
            "interaction_mode", "user_scope", "estimated_user_count", "access_channel", "base_url",
            "public_access", "anonymous_access", "authentication_type", "sso_enabled", "mfa_enabled",
            "role_based_access_enabled", "user_authorization_enforced", "ai_disclosure_enabled",
            "output_review_supported", "user_feedback_enabled", "appeal_or_correction_enabled",
            "source_citations_displayed", "confidence_displayed", "file_upload_enabled",
            "supported_file_types", "voice_input_enabled", "image_input_enabled",
            "generated_content_download_enabled", "conversation_history_enabled",
            "conversation_retention_days", "user_can_delete_history", "input_validation_enabled",
            "input_filtering_enabled", "output_filtering_enabled", "rate_limiting_enabled",
            "session_timeout_enabled", "audit_logging_enabled", "notes",
        )
        self.assertEqual(set(arch.xpath("//field/@name")), set(expected))
        system = etree.fromstring(self.env.ref("grcbit_ai.ai_system_view_form").arch_db)
        tab = system.xpath("//page[@name='agents']/field[@name='agent_line_ids']")[0]
        for mode in ("list", "form"):
            self.assertEqual(set(tab.xpath("./%s//field/@name" % mode)), {"ai_agent_id", "function"})

    def test_integration_uses_the_replacement_schema(self):
        agent = self.env["ai.agent"].create({"name": "Agent"})
        server = self.env["mcp.server"].create({"name": "MCP"})
        integration_model = self.env["ai.integration"]
        integration = integration_model.create({
            "name": "Agent MCP", "integration_type": "mcp", "access_level": "execute",
            "agent_id": agent.id, "mcp_server_id": server.id,
            "production_access": True,
        })
        self.assertEqual(integration.access_level, "execute")
        self.assertEqual(integration.agent_id, agent)
        self.assertTrue(integration.production_access)
        self.assertFalse(integration_model._fields["agent_id"].check_company)
        expected_fields = {
            "name", "description", "active", "agent_id", "application_id", "integration_type",
            "mcp_server_id", "target_it_inventory_id", "access_level",
            "custom_access_description", "identity_type", "authentication_type",
            "production_access", "human_approval_required",
        }
        self.assertLessEqual(expected_fields, set(integration_model._fields))

    def test_agent_links_can_be_removed_without_deleting_shared_records(self):
        user = new_test_user(
            self.env, login="ai_agent_links_user", groups="base.group_user,grcbit_ai.group_ai_contributor",
        )
        agents = self.env["ai.agent"].create([{"name": "First"}, {"name": "Second"}])
        integration = self.env["ai.integration"].create({
            "name": "Shared integration", "integration_type": "mcp",
        })
        llm = self.env["llm.model"].create({"name": "Shared model"})
        agents[0].write({"integration_ids": [(4, integration.id)]})
        agents[0].write({"llm_model_line_ids": [(0, 0, {"llm_model_id": llm.id})]})
        line = agents[0].llm_model_line_ids
        self.assertEqual(integration.agent_id, agents[0])
        agents[0].with_user(user).write({
            "integration_ids": [(3, integration.id)],
            "llm_model_line_ids": [(2, line.id)],
        })
        self.assertFalse(integration.agent_id)
        self.assertTrue(integration.exists())
        self.assertTrue(llm.exists())
        self.assertFalse(line.exists())
        agents[1].unlink()
        self.assertTrue(integration.exists())
        self.assertFalse(integration.agent_id)

    def test_mcp_scanner_sync_preserves_governance_fields(self):
        server = self.env["mcp.server"].create({"name": "Scanner MCP"})
        tool = self.env["mcp.server.tool"].create({
            "name": "sensitive_action", "server_id": server.id,
            "tool_type": "administrative", "approval_required": True,
        })
        server._sync_discovered_records(
            self.env["mcp.server.tool"], [{"name": "sensitive_action", "description": "Discovered"}],
        )
        self.assertEqual(tool.description, "Discovered")
        self.assertEqual(tool.tool_type, "administrative")
        self.assertTrue(tool.approval_required)

    def test_mcp_tool_trifecta_scorecard(self):
        server = self.env["mcp.server"].create({"name": "Trifecta MCP"})
        tool = self.env["mcp.server.tool"].create({
            "name": "fetch_email", "server_id": server.id,
            "trifecta_scorecard_ids": [(0, 0, {
                "read_private_data": True, "read_private_data_description": "Reads mailbox",
                "sees_untrusted_content": True, "can_exfiltrate": False,
            })],
        })
        scorecard = tool.trifecta_scorecard_ids
        self.assertEqual(scorecard.tool_id, tool)
        self.assertEqual(scorecard.read_private_data_description, "Reads mailbox")
        arch = self.env["mcp.server.tool"].get_view(
            self.env.ref("grcbit_ai.mcp_server_tool_architecture_view_form").id, "form",
        )["arch"]
        self.assertIn('string="Trifecta Scorecard"', arch)
        tool.unlink()
        self.assertFalse(scorecard.exists())

    def test_server_trifecta_combines_tools_and_updates_on_changes(self):
        server = self.env["mcp.server"].create({"name": "First server"})
        other = self.env["mcp.server"].create({"name": "Second server"})
        tools = self.env["mcp.server.tool"]
        first = tools.create({"name": "First", "server_id": server.id})
        second = tools.create({"name": "Second", "server_id": server.id})
        private = self.env["mcp.trifecta.scorecard"].create({
            "tool_id": first.id, "read_private_data": True,
        })
        untrusted = self.env["mcp.trifecta.scorecard"].create({
            "tool_id": second.id, "sees_untrusted_content": True, "can_exfiltrate": True,
        })
        self.assertTrue(server.mcp_lethal_trifecta)
        self.assertEqual(server.risk_level, "critical")
        self.assertFalse(other.mcp_lethal_trifecta)

        second.active = False
        self.assertFalse(server.with_context(active_test=False).mcp_lethal_trifecta)
        self.assertEqual(server.risk_level, "unknown")
        second.server_id = other
        self.assertFalse(server.mcp_lethal_trifecta)
        self.assertFalse(other.mcp_lethal_trifecta)
        self.assertEqual(server.risk_level, "unknown")
        first.server_id = other
        self.assertFalse(other.with_context(active_test=False).mcp_lethal_trifecta)
        second.active = True
        self.assertTrue(other.mcp_lethal_trifecta)
        self.assertEqual(other.risk_level, "critical")
        untrusted.sees_untrusted_content = False
        self.assertFalse(other.mcp_lethal_trifecta)
        self.assertEqual(other.risk_level, "unknown")
        untrusted.sees_untrusted_content = True
        self.assertTrue(other.mcp_lethal_trifecta)
        second.unlink()
        self.assertFalse(other.mcp_lethal_trifecta)

    def test_tool_scorecard_unique_and_detail_actions(self):
        server = self.env["mcp.server"].create({"name": "Details server"})
        tool = self.env["mcp.server.tool"].create({"name": "Tool", "server_id": server.id})
        scorecard_model = self.env["mcp.trifecta.scorecard"]
        scorecard = scorecard_model.create({"tool_id": tool.id})
        other_tool = self.env["mcp.server.tool"].create({"name": "Other", "server_id": server.id})
        other_scorecard = scorecard_model.create({"tool_id": other_tool.id})
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            scorecard_model.create({"tool_id": tool.id})
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            other_scorecard.tool_id = tool
        action = tool.action_open_details()
        self.assertEqual((action["res_model"], action["res_id"]), ("mcp.server.tool", tool.id))
        self.assertEqual(action["views"][0][0], self.env.ref("grcbit_ai.mcp_server_tool_architecture_view_form").id)
        action = tool.action_create_trifecta_scorecard()
        self.assertEqual(action["context"]["default_tool_id"], tool.id)
        self.assertEqual(action["views"][0][0], self.env.ref("grcbit_ai.mcp_trifecta_scorecard_view_form").id)
        server_view = etree.fromstring(self.env.ref("grcbit_ai.mcp_server_view_form").arch_db)
        self.assertTrue(server_view.xpath("//field[@name='tool_ids']/list/button[@name='action_open_details']"))
        tool_view = etree.fromstring(self.env.ref("grcbit_ai.mcp_server_tool_architecture_view_form").arch_db)
        self.assertTrue(tool_view.xpath("//page[@name='trifecta_scorecard']/button[@name='action_create_trifecta_scorecard']"))
        form = etree.fromstring(self.env.ref("grcbit_ai.mcp_trifecta_scorecard_view_form").arch_db)
        for field in ("read_private_data", "sees_untrusted_content", "can_exfiltrate"):
            self.assertTrue(form.xpath("//field[@name='%s']" % field))
            self.assertTrue(form.xpath("//field[@name='%s_description']" % field))
        scorecard.unlink()
        self.assertFalse(tool.trifecta_scorecard_ids)

    def test_server_trifecta_overrides_scan_and_restores_latest_risk(self):
        server = self.env["mcp.server"].create({
            "name": "Scanned server", "endpoint_url": "https://example.com",
        })
        tool = self.env["mcp.server.tool"].create({"name": "Tool", "server_id": server.id})
        scorecard = self.env["mcp.trifecta.scorecard"].create({
            "tool_id": tool.id, "read_private_data": True, "sees_untrusted_content": True,
            "can_exfiltrate": True,
        })
        with patch("odoo.addons.grcbit_ai.models.mcp_server.McpScanner") as scanner:
            scanner.return_value.scan.return_value = {
                "reachable": True, "tools": [], "resources": [], "prompts": [],
                "findings": [], "risk_score": 1.0, "risk_level": "low",
            }
            server.action_scan_mcp_server()
        self.assertEqual(server.risk_level, "critical")
        self.assertEqual(server.scan_history_ids.risk_level, "low")
        self.env["mcp.server.scan"].create({
            "server_id": server.id, "status": "failed", "risk_level": "high",
            "scan_date": "2099-01-02 00:00:00",
        })
        scorecard.can_exfiltrate = False
        self.assertFalse(server.mcp_lethal_trifecta)
        self.assertEqual(server.risk_level, "low")
        scan = self.env["mcp.server.scan"].create({
            "server_id": server.id, "status": "auth_required", "risk_level": "high",
            "scan_date": "2099-01-01 00:00:00",
        })
        self.assertEqual(server.risk_level, "high")
        scan.unlink()
        self.assertEqual(server.risk_level, "low")

    def test_llm_provider_is_third_party_and_hosting_choices_have_help(self):
        provider = self.env["third.party"].create({"name": "Model Provider", "description": "Provider"})
        model = self.env["llm.model"].create({"name": "Hosted Model", "provider": provider.id})
        self.assertEqual(model.provider, provider)
        field = self.env["llm.model"]._fields["hosting_type"]
        self.assertEqual(
            [key for key, _label in field.selection],
            ["provider_hosted", "cloud_hosted", "self_hosted", "local", "hybrid"],
        )
        self.assertIn("The provider operates the model", field.help)
        self.assertIn("distributed across environments", field.help)

    def test_description_labels_and_integration_menu_group(self):
        for xml_id in ("ai_agent_view_form", "ai_knowledge_source_view_form"):
            arch = etree.fromstring(self.env.ref("grcbit_ai.%s" % xml_id).arch_db)
            self.assertTrue(arch.xpath("//field[@name='description' and @string='Description']"))
        self.assertEqual(self.env.ref("grcbit_ai.ai_integration_menu").name, "AI Integrations")
        self.assertFalse(self.env.ref("grcbit_ai.ai_agent_mcp_connection_menu", raise_if_not_found=False))
        self.assertEqual(self.env.ref("grcbit_ai.llm_model_menu").parent_id,
                         self.env.ref("grcbit_ai.ai_agent_menu_group"))
        self.assertEqual(self.env.ref("grcbit_ai.ai_agent_menu_group").name, "AI Agents & Applications")
        self.assertEqual(self.env.ref("grcbit_ai.mcp_menu_group").name, "MCP Resources")
        self.assertEqual(self.env.ref("grcbit_ai.ai_integration_menu").parent_id,
                         self.env.ref("grcbit_ai.ai_integration_menu_group"))

    def test_agent_llm_and_integration_tabs(self):
        arch = etree.fromstring(self.env.ref("grcbit_ai.ai_agent_view_form").arch_db)
        self.assertTrue(arch.xpath("//page[@name='llm_models']/field[@name='llm_model_line_ids']"))
        self.assertTrue(arch.xpath("//page[@name='integrations']/field[@name='integration_ids']"))
        integration_arch = etree.fromstring(self.env.ref("grcbit_ai.ai_integration_view_form").arch_db)
        agent_field = integration_arch.xpath("//field[@name='agent_id']")[0]
        self.assertIsNone(agent_field.get("required"))
        self.assertIsNone(agent_field.get("invisible"))
        self.assertEqual(self.env["ai.integration"]._fields["agent_id"].type, "many2one")
        integration_tab = arch.xpath("//page[@name='integrations']/field[@name='integration_ids']/form")
        self.assertFalse(integration_tab)
        for name in ("llm_model_line_ids", "integration_ids"):
            list_view = arch.xpath("//field[@name='%s']/list" % name)[0]
            self.assertNotEqual(list_view.get("delete"), "0")

    def test_ai_form_sheets_use_full_width(self):
        for xml_id in (
            "ai_system_view_form", "ai_use_case_view_form", "ai_application_view_form",
            "ai_agent_view_form", "ai_integration_view_form", "ai_knowledge_source_view_form",
            "mcp_server_tool_architecture_view_form", "ai_system_it_component_view_form",
            "llm_model_view_form", "mcp_server_view_form", "mcp_server_scan_view_form",
            "mcp_server_finding_view_form", "rule_view_form",
            "ai_system_application_view_form", "ai_system_agent_view_form",
            "ai_agent_llm_model_view_form", "mcp_server_resource_view_form",
            "mcp_server_prompt_view_form", "mcp_client_capability_view_form",
            "ai_app_view_form",
        ):
            arch = etree.fromstring(self.env.ref("grcbit_ai." + xml_id).arch_db)
            self.assertEqual(len(arch.xpath("./sheet/div[@class='o_grcbit_ai_full_width']")), 1, xml_id)
            self.assertFalse(arch.xpath("./chatter"), xml_id)

    def test_knowledge_source_form_has_guiding_placeholders(self):
        arch = etree.fromstring(self.env.ref("grcbit_ai.ai_knowledge_source_view_form").arch_db)
        self.assertEqual(
            arch.xpath("//field[@name='name']")[0].get("placeholder"),
            "e.g. Information Security Policies",
        )
        self.assertEqual(
            arch.xpath("//field[@name='description']")[0].get("placeholder"),
            "Describe the source content, scope, and intended use.",
        )

    def test_llm_fields_use_two_columns(self):
        llm = etree.fromstring(self.env.ref("grcbit_ai.llm_model_view_form").arch_db)
        self.assertEqual(len(llm.xpath("./sheet/group[1]/group")), 2)

    def test_embedded_ai_forms_use_full_width(self):
        for xml_id in ("ai_system_view_form", "ai_agent_view_form", "mcp_server_view_form"):
            arch = etree.fromstring(self.env.ref("grcbit_ai." + xml_id).arch_db)
            for form in arch.xpath(".//field/form"):
                self.assertTrue(form.xpath(
                    "./div[@class='o_grcbit_ai_full_width'] | "
                    "./sheet/div[@class='o_grcbit_ai_full_width']"
                ), xml_id)

    def test_agent_governance_fields_and_form_sections(self):
        agent = self.env["ai.agent"].create({"name": "Governance Agent"})
        self.assertEqual(agent.agent_type, "assistant")
        self.assertEqual(agent.autonomy_level, "assistive")
        self.assertTrue(agent.human_oversight_required)
        self.assertEqual(agent.memory_type, "none")
        self.assertNotIn("company_id", agent._fields)
        self.assertNotIn("status", agent._fields)
        self.assertNotIn("human_approval_required", agent._fields)

        arch = etree.fromstring(self.env.ref("grcbit_ai.ai_agent_view_form").arch_db)
        for field in ("name", "description", "active", "owner_id", "technical_owner_id", "notes"):
            self.assertTrue(arch.xpath("//sheet//field[@name='%s']" % field))
        for page, field_names in {
            "agent_function": (
                "agent_type", "role", "goal", "instructions_summary",
                "autonomy_level", "human_oversight_required",
            ),
            "memory": ("memory_enabled", "memory_type"),
            "capabilities": (
                "internet_access_enabled", "code_execution_enabled", "browser_access_enabled",
            ),
        }.items():
            page_arch = arch.xpath("//page[@name='%s']" % page)
            self.assertTrue(page_arch)
            for field_name in field_names:
                self.assertTrue(page_arch[0].xpath(".//field[@name='%s']" % field_name))
        self.assertTrue(agent._fields["llm_model_line_ids"])
        self.assertTrue(agent._fields["integration_ids"])

    def test_llm_model_has_no_self_reference(self):
        self.assertNotIn("base_model_id", self.env["llm.model"]._fields)
        for xml_id in ("ai_system_view_form", "ai_agent_view_form", "llm_model_view_form"):
            arch = self.env.ref("grcbit_ai.%s" % xml_id).arch_db
            self.assertNotIn('<field name="active"/>', arch)

    def test_views_and_menus(self):
        form = etree.fromstring(self.env.ref("grcbit_ai.ai_system_view_form").arch_db)
        self.assertTrue(form.xpath("//page[@name='use_cases']/field[@name='use_case_ids']"))
        applications = form.xpath("//page[@name='applications' and @string='AI Applications']/field[@name='application_line_ids']")[0]
        for mode in ("list", "form"):
            for name in ("application_id", "description"):
                self.assertTrue(applications.xpath("./%s//field[@name='%s']" % (mode, name)))
        use_cases = form.xpath("//page[@name='use_cases']/field[@name='use_case_ids']")[0]
        self.assertEqual(use_cases.xpath("./list/@open_form_view"), ["1"])
        for mode in ("list", "form"):
            self.assertTrue(use_cases.xpath("./%s//field[@name='risk_id' and @widget='risk_level_many2one']" % mode))
            self.assertTrue(use_cases.xpath("./%s//field[@name='data_inventory_ids']" % mode))
        for page in ("hosts", "integrations", "models", "mcp", "legacy_applications", "it_inventory"):
            self.assertFalse(form.xpath("//page[@name='%s']" % page))
        use_case = etree.fromstring(self.env["ai.use.case"].get_view(view_type="form")["arch"])
        self.assertEqual(
            set(use_case.xpath("//sheet//field/@name")),
            {"name", "description", "business_process_ids", "risk_id", "risk_value", "data_inventory_ids"},
        )
        root = self.env.ref("grcbit_ai.mcp_server_menu_root")
        menus = root.child_id.sorted(lambda menu: (menu.sequence, menu.id))
        self.assertEqual(menus[0], self.env.ref("grcbit_ai.ai_system_menu"))
        self.assertEqual(self.env.ref("grcbit_ai.ai_agent_menu").parent_id, self.env.ref("grcbit_ai.ai_agent_menu_group"))
        self.assertEqual(self.env.ref("grcbit_ai.mcp_server_menu").parent_id, self.env.ref("grcbit_ai.mcp_menu_group"))
        self.assertEqual(self.env.ref("grcbit_ai.mcp_server_menu").action.res_model, "mcp.server")
        self.assertIn('name="action_scan_mcp_server"', self.env.ref("grcbit_ai.mcp_server_view_form").arch_db)

    def test_risk_factor_supports_ai_system_assessments(self):
        risk = self.env["risk.factor"].create({
            "name": "AI system risk", "risk_assessment_type": "ai_system", "ai_system_id": self.system.id,
            "consequence": "Consequence",
            "impact_level_id": self.env.ref("grcbit_risk_management.impact_level_5").id,
            "probability_level_id": self.env.ref("grcbit_risk_management.probability_level_5").id,
            "responsible": self.env.user.id,
            "quantification": 1,
        })
        self.assertEqual(risk.ai_system_id, self.system)

    def test_risk_reassigns_ai_subject_without_ai_access(self):
        process = self.env["business.process"].create({"process_name": "AI process"})
        risk = self.env["risk.factor"].create({
            "name": "AI subject", "risk_assessment_type": "ai_system", "ai_system_id": self.system.id,
            "consequence": "Consequence",
            "impact_level_id": self.env.ref("grcbit_risk_management.impact_level_1").id,
            "probability_level_id": self.env.ref("grcbit_risk_management.probability_level_1").id,
            "responsible": self.env.user.id,
            "quantification": 1,
        })
        user = new_test_user(
            self.env, login="risk_without_ai_access",
            groups="base.group_user,grcbit_base.group_risk_contributor",
        )
        new_risk = self.env["risk.factor"].with_user(user).create({
            "name": "Process subject", "business_process_id": process.id,
            "consequence": "Consequence",
            "impact_level_id": self.env.ref("grcbit_risk_management.impact_level_1").id,
            "probability_level_id": self.env.ref("grcbit_risk_management.probability_level_1").id,
            "responsible": self.env.user.id,
            "quantification": 1,
        })
        self.assertEqual(new_risk.risk_assessment_type, "process")
        risk.with_user(user).write({"business_process_id": process.id})
        self.assertFalse(risk.ai_system_id)
        self.assertEqual(risk.risk_assessment_type, "process")
        self.assertEqual(risk.business_process_id, process)
        risk.write({"ai_system_id": self.system.id})
        self.assertEqual(risk.risk_assessment_type, "ai_system")
        self.assertFalse(risk.business_process_id)
