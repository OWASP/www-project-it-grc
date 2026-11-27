from lxml import etree
from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user


@tagged("post_install", "-at_install")
class TestAiIntegrations(TransactionCase):
    def test_integration_source_is_exclusive(self):
        agent = self.env["ai.agent"].create({"name": "Agent"})
        app = self.env["ai.application"].create({"name": "Application"})
        integration = self.env["ai.integration"].create({
            "name": "Integration", "integration_type": "rest_api", "agent_id": agent.id,
        })
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            integration.application_id = app.id
        integration.write({"agent_id": False, "application_id": app.id})
        self.assertEqual(integration.application_id, app)
        self.assertFalse(integration.agent_id)
        self.assertNotIn("purpose", integration._fields)
        self.assertNotIn("notes", integration._fields)

    def test_existing_mcp_and_security_behavior(self):
        vendor = self.env["third.party"].create({"name": "MCP Vendor", "description": "Service provider"})
        server = self.env["mcp.server"].create({"name": "MCP", "third_party_id": vendor.id})
        server.action_archive()
        self.assertFalse(server.active)
        server.action_unarchive()
        self.assertEqual(server.third_party_id, vendor)
        agent = self.env["ai.agent"].create({"name": "Agent"})
        integration = self.env["ai.integration"].create({
            "name": "MCP integration", "integration_type": "mcp", "agent_id": agent.id,
            "mcp_server_id": server.id, "authentication_type": "none", "identity_type": "service_account",
        })
        self.assertEqual(integration.identity_type, "service_account")
        for field in ("mcp_server_ids", "ai_host_ids", "ai_system_ids", "mcp_tool_ids", "ai_application_ids"):
            self.assertNotIn(field, self.env["it.inventory"]._fields)
        user = new_test_user(self.env, login="mcp_ai_vendor_user", groups="base.group_user,grcbit_ai.group_ai")
        self.assertTrue(self.env["third.party"].with_user(user).has_access("read"))
        self.assertFalse(self.env["third.party"].with_user(user).has_access("create"))
        rule = self.env.ref("grcbit_ai.rule_anonymous_access")
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            rule.copy({"code": rule.code})

    def test_relation_lines_and_many2many(self):
        inventory = self.env["it.inventory"].create({
            "name": "Integration IT system", "description": "Test",
            "environment": self.env.ref("grcbit_base.it_environment_production").id,
        })
        other = self.env["it.inventory"].create({
            "name": "Second integration IT system", "description": "Test",
            "environment": self.env.ref("grcbit_base.it_environment_production").id,
        })
        knowledge = self.env["ai.knowledge.source"].create({"name": "Knowledge", "description": "Catalog"})
        data = self.env["data.inventory"].create({
            "name": "Data", "description": "Catalog",
            "data_classification_id": self.env.ref("grcbit_base.data_classification_public").id,
        })
        integration = self.env["ai.integration"].create({
            "name": "Integration", "integration_type": "rest_api",
            "it_system_line_ids": [Command.create({"it_inventory_id": inventory.id, "description": "IT link"})],
            "knowledge_source_line_ids": [Command.create({"knowledge_source_id": knowledge.id, "description": "Knowledge link"})],
            "data_source_line_ids": [Command.create({"data_source_id": data.id, "description": "Data link"})],
        })
        self.assertEqual(integration._fields["target_it_inventory_id"].type, "many2many")
        self.assertEqual(integration.target_it_inventory_id, inventory)
        integration.target_it_inventory_id = [Command.set((inventory | other).ids)]
        self.assertEqual(integration.it_system_line_ids.filtered(lambda line: line.it_inventory_id == inventory).description, "IT link")
        self.assertEqual(integration.target_it_inventory_id, inventory | other)
        for line in integration.it_system_line_ids:
            self.assertEqual(line.action_view_details()["res_id"], line.id)
        for line in (integration.knowledge_source_line_ids, integration.data_source_line_ids):
            self.assertEqual(line.action_view_details()["res_id"], line.id)
            self.assertTrue(line.description)
        self.assertEqual(integration.data_source_line_ids.data_source_id, data)
        self.assertEqual(integration.data_source_line_ids._fields["data_source_id"].comodel_name, "data.inventory")
        self.assertNotIn("ai.data.source", self.env)
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            self.env["ai.integration.it.system"].create({
                "integration_id": integration.id, "it_inventory_id": inventory.id,
            })
        integration.target_it_inventory_id = [Command.set(other.ids)]
        self.assertEqual(integration.it_system_line_ids.it_inventory_id, other)
        integration.knowledge_source_line_ids.unlink()
        integration.data_source_line_ids.unlink()
        self.assertTrue(knowledge.exists())
        self.assertTrue(data.exists())
        direct = self.env["ai.integration"].create({
            "name": "Direct selection", "integration_type": "rest_api",
            "target_it_inventory_id": [Command.set((inventory | other).ids)],
        })
        self.assertEqual(direct.it_system_line_ids.it_inventory_id, inventory | other)

    def test_system_component_and_company_isolation(self):
        system = self.env["ai.system"].create({"name": "System"})
        component = self.env["it.components"].create({"name": "AI component"})
        port = self.env["tcp.ports"].search([], limit=1)
        system.write({"it_component_ids": [Command.create({
            "it_component_id": component.id, "ip": "192.0.2.1",
            "description": "Component", "tcp_inventory_ids": [Command.create({"tcp_ports_id": port.id})],
        })]})
        self.assertEqual(system.it_component_ids.tcp_inventory_ids.tcp_ports_id, port)
        company = self.env["res.company"].create({"name": "Other AI company"})
        other_system = self.env["ai.system"].create({"name": "Other", "company_id": company.id})
        line = self.env["ai.system.it.component"].create({
            "system_id": other_system.id, "it_component_id": component.id,
        })
        user = new_test_user(self.env, login="ai_component_user", groups="base.group_user,grcbit_ai.group_ai",
                             company_id=system.company_id.id, company_ids=[Command.set(system.company_id.ids)])
        with self.assertRaises(AccessError):
            line.with_user(user).read(["description"])

    def test_views_and_menus(self):
        form = etree.fromstring(self.env.ref("grcbit_ai.ai_integration_view_form").arch_db)
        for page, field in (
            ("it_systems", "it_system_line_ids"), ("knowledge_sources", "knowledge_source_line_ids"),
            ("data_sources", "data_source_line_ids"),
        ):
            self.assertTrue(form.xpath("//page[@name=$page]/field[@name=$field]/list/button[@name='action_view_details']", page=page, field=field))
        group = self.env.ref("grcbit_ai.ai_integration_menu_group")
        for xmlid in ("ai_integration_menu", "ai_knowledge_source_menu", "ai_data_source_menu"):
            self.assertEqual(self.env.ref("grcbit_ai." + xmlid).parent_id, group)
        user = new_test_user(
            self.env, login="ai_menu_viewer", groups="base.group_user,grcbit_ai.group_ai",
        )
        visible = self.env["ir.ui.menu"].with_user(user)._visible_menu_ids()
        self.assertNotIn(self.env.ref("grcbit_ai.ai_data_source_menu").id, visible)
        self.assertFalse(self.env.ref("grcbit_ai.ai_data_source_menu").active)
        for xmlid in ("ai_integration_menu", "ai_knowledge_source_menu"):
            self.assertIn(self.env.ref("grcbit_ai." + xmlid).id, visible)
        self.assertEqual(self.env.ref("grcbit_ai.ai_application_menu").parent_id,
                         self.env.ref("grcbit_ai.ai_agent_menu_group"))
        self.assertEqual(self.env.ref("grcbit_ai.ai_data_source_action").res_model, "data.inventory")

    def test_component_form_matches_it_inventory(self):
        parser = etree.XMLParser(remove_blank_text=True)
        system = etree.fromstring(self.env.ref("grcbit_ai.ai_system_view_form").arch_db, parser)
        inventory = etree.fromstring(self.env.ref("grcbit_base.it_inventory_form").arch_db, parser)
        for marker in system.xpath("//page[@name='it_component']//div[@class='o_grcbit_ai_full_width']"):
            marker.getparent().remove(marker)
        xpath = "//page[@name='it_component']/field[@name='it_component_ids']"
        self.assertEqual(etree.tostring(system.xpath(xpath)[0]), etree.tostring(inventory.xpath(xpath)[0]))
        ai_form = etree.fromstring(self.env.ref("grcbit_ai.ai_system_it_component_view_form").arch_db, parser)
        it_form = etree.fromstring(self.env.ref("grcbit_base.it_inventory_component_form").arch_db, parser)
        marker = ai_form.xpath("./sheet/div[@class='o_grcbit_ai_full_width']")[0]
        marker.getparent().remove(marker)
        self.assertEqual(etree.tostring(ai_form), etree.tostring(it_form))
