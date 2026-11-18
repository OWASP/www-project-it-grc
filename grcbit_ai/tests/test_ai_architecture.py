from lxml import etree
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestAiArchitecture(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.system = cls.env["ai.system"].create({"name": "Architecture Test System", "user_qty": 12})

    def test_system_is_the_pivot_for_assets(self):
        application = self.env["ai.application"].create({"name": "Application"})
        agent = self.env["ai.agent"].create({"name": "Agent"})
        host = self.env["ai.host"].create({"name": "Host", "product": "Test"})
        integration = self.env["ai.integration"].create({"name": "Integration", "agent_id": agent.id})
        source = self.env["ai.knowledge.source"].create({"name": "Knowledge"})
        llm = self.env["llm.model"].create({"name": "Model"})
        server = self.env["mcp.server"].create({"name": "MCP"})
        mcp_integration = self.env["ai.integration"].create({
            "name": "Agent MCP", "integration_type": "mcp",
            "agent_id": agent.id, "mcp_server_id": server.id,
        })
        self.system.write({
            "application_ids": [(4, application.id)], "agent_ids": [(4, agent.id)],
            "host_ids": [(4, host.id)], "integration_ids": [(4, integration.id), (4, mcp_integration.id)],
            "knowledge_source_ids": [(4, source.id)], "llm_model_ids": [(4, llm.id)],
            "mcp_server_ids": [(4, server.id)],
        })
        self.assertEqual(self.system.host_ids, host)
        self.assertIn(mcp_integration, self.system.integration_ids)
        self.assertEqual(self.system.knowledge_source_ids, source)
        agent.write({
            "llm_model_ids": [(4, llm.id)],
            "llm_model_description": "Used for support responses",
        })
        self.assertEqual(agent.llm_model_ids, llm)
        self.assertEqual(agent.llm_model_description, "Used for support responses")
        self.assertTrue(self.env["ai.agent"]._fields["llm_model_ids"].type == "many2many")
        for model, names in {
            "ai.host": ("ai_system_id", "vendor", "environment"),
            "ai.application": ("ai_system_id", "ai_host_id", "agent_ids"),
            "ai.agent": ("ai_system_id", "ai_host_id", "application_ids", "integration_ids"),
            "ai.integration": ("ai_system_id", "ai_application_id", "ai_agent_id", "business_process_ids", "notes"),
            "mcp.server": ("ai_host_ids", "ai_host_connection_ids"),
        }.items():
            for name in names:
                self.assertNotIn(name, self.env[model]._fields)
        self.assertNotIn("ai.agent.mcp.connection", self.env)

    def test_use_case_and_it_inventory(self):
        process = self.env["business.process"].create({"process_name": "Support"})
        use_case = self.env["ai.use.case"].create({
            "name": "Support Assistant", "description": "Help users",
            "business_process_ids": [(4, process.id)],
        })
        inventory = self.env["it.inventory"].create({
            "name": "Support System", "description": "Support infrastructure",
            "environment": self.env.ref("grcbit_base.it_environment_production").id,
        })
        self.system.write({"use_case_ids": [(4, use_case.id)], "it_inventory_ids": [(4, inventory.id)]})
        self.assertEqual(self.system.use_case_ids.business_process_ids, process)
        self.assertEqual(self.system.it_inventory_ids, inventory)
        self.assertNotIn("ai_host_id", use_case._fields)
        self.assertNotIn("it_component_ids", self.system._fields)
        with self.assertRaises(ValidationError):
            self.system.user_qty = -1

    def test_mcp_integration_requires_agent_server_and_matching_tools(self):
        agent = self.env["ai.agent"].create({"name": "Agent"})
        server = self.env["mcp.server"].create({"name": "MCP"})
        other = self.env["mcp.server"].create({"name": "Other MCP"})
        tool = self.env["mcp.server.tool"].create({"name": "tool", "server_id": other.id})
        integration_model = self.env["ai.integration"]
        with self.assertRaises(ValidationError):
            integration_model.create({"name": "Incomplete MCP", "integration_type": "mcp"})
        integration = integration_model.create({
            "name": "Agent MCP", "integration_type": "mcp",
            "agent_id": agent.id, "mcp_server_id": server.id,
        })
        with self.assertRaises(ValidationError):
            integration.allowed_tool_ids = [(4, tool.id)]

    def test_application_process_lines_and_knowledge_sources(self):
        application = self.env["ai.application"].create({"name": "Application"})
        process = self.env["business.process"].create({"process_name": "Support"})
        source = self.env["ai.knowledge.source"].create({"name": "Policies"})
        line = self.env["ai.application.business.process"].create({
            "application_id": application.id, "business_process_id": process.id,
            "use_cases": "Answer support questions",
        })
        application.knowledge_source_ids = [(4, source.id)]
        self.assertIn(line, application.business_process_line_ids)
        self.assertEqual(line.use_cases, "Answer support questions")
        self.assertEqual(application.knowledge_source_ids, source)
        self.assertNotIn("data_classification_id", source._fields)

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
        self.assertEqual(self.env.ref("grcbit_ai.ai_integration_menu").name, "Integrations")
        self.assertFalse(self.env.ref("grcbit_ai.ai_agent_mcp_connection_menu", raise_if_not_found=False))
        self.assertEqual(self.env.ref("grcbit_ai.llm_model_menu").parent_id,
                         self.env.ref("grcbit_ai.ai_agent_menu_group"))
        self.assertEqual(self.env.ref("grcbit_ai.mcp_menu_group").name, "MCP & Integration")

    def test_agent_llm_tab_and_integration_agent_requirement(self):
        arch = etree.fromstring(self.env.ref("grcbit_ai.ai_agent_view_form").arch_db)
        self.assertTrue(arch.xpath("//page[@name='llm_models']/field[@name='llm_model_ids']"))
        self.assertTrue(arch.xpath("//page[@name='llm_models']/field[@name='llm_model_description']"))
        integration_arch = etree.fromstring(self.env.ref("grcbit_ai.ai_integration_view_form").arch_db)
        agent_field = integration_arch.xpath("//field[@name='agent_id']")[0]
        self.assertEqual(agent_field.get("required"), "1")
        self.assertIsNone(agent_field.get("invisible"))
        self.assertTrue(self.env["ai.integration"]._fields["agent_id"].required)

    def test_llm_model_has_no_self_reference(self):
        self.assertNotIn("base_model_id", self.env["llm.model"]._fields)
        for xml_id in ("ai_system_view_form", "ai_agent_view_form", "llm_model_view_form"):
            arch = self.env.ref("grcbit_ai.%s" % xml_id).arch_db
            self.assertNotIn('<field name="active"/>', arch)

    def test_views_and_menus(self):
        form = etree.fromstring(self.env.ref("grcbit_ai.ai_system_view_form").arch_db)
        self.assertTrue(form.xpath("//page[@name='use_cases']/field[@name='use_case_ids']"))
        self.assertTrue(form.xpath("//page[@name='it_inventory']/field[@name='it_inventory_ids']"))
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
            "responsible": self.env["hr.employee"].create({"name": "Owner"}).id,
            "quantification": 1,
        })
        self.assertEqual(risk.ai_system_id, self.system)
