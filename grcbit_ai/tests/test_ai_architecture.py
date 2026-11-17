# -*- coding: utf-8 -*-
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestAiArchitecture(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.system_model = cls.env["ai.system"]
        cls.system = cls.system_model.create({
            "name": "Architecture Test System",
            "company_id": cls.env.company.id,
        })

    def _create_host(self, name, system=None):
        return self.env["ai.host"].create({
            "name": name,
            "product": "Test AI Platform",
            "company_id": self.env.company.id,
            "ai_system_id": system.id if system else False,
        })

    def _create_host_mcp_connection(self, host, server):
        return self.env["ai.host.mcp.connection"].create({
            "ai_host_id": host.id,
            "mcp_server_id": server.id,
        })

    def test_application_agent_system_relationships(self):
        application = self.env["ai.application"].create({
            "name": "Customer Support Application",
            "ai_system_id": self.system.id,
        })
        agent = self.env["ai.agent"].create({
            "name": "Support Agent",
            "ai_system_id": self.system.id,
            "application_ids": [(4, application.id)],
        })
        self.assertIn(application, self.system.application_ids)
        self.assertIn(agent, self.system.agent_ids)
        self.assertIn(agent, application.agent_ids)

    def test_rejects_agent_application_from_another_system(self):
        other_system = self.system_model.create({"name": "Other System"})
        application = self.env["ai.application"].create({
            "name": "Other Application",
            "ai_system_id": other_system.id,
        })
        agent = self.env["ai.agent"].create({
            "name": "System Agent",
            "ai_system_id": self.system.id,
        })
        with self.assertRaises(ValidationError):
            agent.application_ids = [(4, application.id)]

    def test_mcp_assignment_is_scoped_to_the_agent_host_and_server_tools(self):
        host = self._create_host("Agent Runtime", self.system)
        agent = self.env["ai.agent"].create({
            "name": "Inventory Agent",
            "ai_system_id": self.system.id,
            "ai_host_id": host.id,
        })
        server = self.env["mcp.server"].create({"name": "Inventory MCP"})
        connection = self._create_host_mcp_connection(host, server)
        tool = self.env["mcp.server.tool"].create({
            "name": "list_inventory",
            "server_id": server.id,
        })
        assignment = self.env["ai.agent.mcp.connection"].create({
            "agent_id": agent.id,
            "host_connection_id": connection.id,
            "allowed_tool_ids": [(4, tool.id)],
        })
        self.assertIn(assignment, self.system.mcp_connection_ids)
        self.assertIn(server, self.system.mcp_server_ids)

        other_server = self.env["mcp.server"].create({"name": "Other MCP"})
        other_tool = self.env["mcp.server.tool"].create({
            "name": "unrelated_tool",
            "server_id": other_server.id,
        })
        with self.assertRaises(ValidationError):
            assignment.allowed_tool_ids = [(4, other_tool.id)]

    def test_rejects_mcp_assignment_for_another_host(self):
        agent_host = self._create_host("Agent Host", self.system)
        other_host = self._create_host("Other Host", self.system)
        agent = self.env["ai.agent"].create({
            "name": "Host Scoped Agent",
            "ai_system_id": self.system.id,
            "ai_host_id": agent_host.id,
        })
        server = self.env["mcp.server"].create({"name": "Scoped MCP"})
        connection = self._create_host_mcp_connection(other_host, server)
        with self.assertRaises(ValidationError):
            self.env["ai.agent.mcp.connection"].create({
                "agent_id": agent.id,
                "host_connection_id": connection.id,
            })

    def test_mcp_scanner_sync_preserves_governance_fields(self):
        server = self.env["mcp.server"].create({"name": "Scanner MCP"})
        tool = self.env["mcp.server.tool"].create({
            "name": "sensitive_action",
            "description": "Original description",
            "server_id": server.id,
            "tool_type": "administrative",
            "approval_required": True,
        })
        server._sync_discovered_records(
            self.env["mcp.server.tool"],
            [{"name": "sensitive_action", "description": "Discovered description"}],
        )
        self.assertEqual(tool.description, "Discovered description")
        self.assertEqual(tool.tool_type, "administrative")
        self.assertTrue(tool.approval_required)

    def test_system_has_it_components_and_no_inventory_or_process_links(self):
        fields = self.system_model.fields_get()
        for name in ("it_inventory_ids", "business_process_ids", "llm_model_ids"):
            self.assertNotIn(name, fields)
        component = self.env["it.components"].create({"name": "AI test component"})
        port = self.env["tcp.ports"].create({"name": "AI test 8443"})
        line = self.env["ai.system.it.component"].create({
            "ai_system_id": self.system.id,
            "it_component_id": component.id,
            "tcp_port_ids": [(0, 0, {"tcp_ports_id": port.id})],
        })
        self.assertEqual(self.system.it_component_ids, line)
        self.assertEqual(line.tcp_port_ids.tcp_ports_id, port)

    def test_knowledge_source_is_linked_from_the_system_side(self):
        self.assertNotIn("ai_system_id", self.env["ai.knowledge.source"]._fields)
        application = self.env["ai.application"].create({
            "name": "RAG Application", "ai_system_id": self.system.id,
        })
        source = self.env["ai.knowledge.source"].create({
            "name": "Policies", "application_ids": [(4, application.id)],
        })
        self.assertEqual(self.system.knowledge_source_ids, source)

    def test_llm_model_has_no_self_reference_and_records_archive_natively(self):
        self.assertNotIn("base_model_id", self.env["llm.model"]._fields)
        for xml_id in ("ai_system_view_form", "ai_agent_view_form", "llm_model_view_form"):
            arch = self.env.ref("grcbit_ai.%s" % xml_id).arch_db
            self.assertNotIn('<field name="active"/>', arch)

    def test_risk_factor_supports_ai_system_assessments(self):
        field = self.env["risk.factor"]._fields["risk_assessment_type"]
        selection = dict(field.selection)
        self.assertEqual(selection["it_system"], "IT System")
        self.assertEqual(selection["ai_system"], "AI System")
        self.assertNotIn("it", selection)
        risk = self.env["risk.factor"].create({
            "name": "AI system risk",
            "risk_assessment_type": "ai_system",
            "ai_system_id": self.system.id,
        })
        self.assertEqual(risk.ai_system_id, self.system)

    def test_mcp_server_menu_and_scan_button_are_available(self):
        menu = self.env.ref("grcbit_ai.mcp_server_menu")
        self.assertEqual(menu.action.res_model, "mcp.server")
        arch = self.env.ref("grcbit_ai.mcp_server_view_form").arch_db
        self.assertIn('name="action_scan_mcp_server"', arch)
