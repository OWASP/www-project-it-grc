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
