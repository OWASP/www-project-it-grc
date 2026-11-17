# -*- coding: utf-8 -*-
from psycopg2 import IntegrityError
from lxml import etree

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase, new_test_user


@tagged("post_install", "-at_install")
class TestAiHostInventory(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.host_model = cls.env["ai.host"]
        cls.connection_model = cls.env["ai.host.mcp.connection"]
        cls.host = cls.host_model.create({"name": "Production Support Agent", "product": "Internal Support Agent",
            "host_type": "agent_platform", "deployment_model": "cloud", "environment": "production",
            "status": "active", "company_id": cls.env.company.id, "network_exposure": "internet_authenticated",
            "authentication_type": "entra_id", "data_classification": "confidential", "filesystem_access": "none"})

    def _create_mcp_server(self):
        return self.env["mcp.server"].create({"name": "Test MCP Server"})

    def test_server_vendor_and_archive(self):
        vendor = self.env["third.party"].create({
            "name": "MCP Vendor", "description": "MCP service provider",
        })
        server = self.env["mcp.server"].create({
            "name": "Vendor MCP Server", "third_party_id": vendor.id,
        })
        self.assertEqual(server.third_party_id, vendor)
        server.action_archive()
        self.assertFalse(server.active)
        self.assertNotIn(server, self.env["mcp.server"].search([("id", "=", server.id)]))
        server.action_unarchive()
        self.assertTrue(server.active)
        self.assertEqual(server.third_party_id, vendor)

    def test_ai_user_can_read_but_not_create_vendors(self):
        user = new_test_user(self.env, login="mcp_ai_vendor_user", groups="base.group_user,grcbit_ai.group_ai")
        vendors = self.env["third.party"].with_user(user)
        self.assertTrue(vendors.has_access("read"))
        self.assertFalse(vendors.has_access("create"))

    def test_create_ai_host(self):
        self.assertEqual(self.host.environment, "production")
        self.assertEqual(self.host.mcp_server_count, 0)

    def test_it_system_can_link_and_unlink_ai_inventory(self):
        system = self.env["it.inventory"].create({
            "name": "AI inventory system",
            "description": "System hosting AI services",
            "environment": self.env.ref("grcbit_base.it_environment_production").id,
        })
        server = self._create_mcp_server()
        ai_system = self.env["ai.system"].create({"name": "Linked AI System"})
        user = new_test_user(
            self.env, login="it_inventory_link_user",
            groups="base.group_user,grcbit_base.group_asset_management,grcbit_ai.group_ai",
        )
        with Form(system.with_user(user), view="grcbit_base.it_inventory_form") as form:
            form.mcp_server_ids.add(server.with_user(user))
            form.ai_host_ids.add(self.host.with_user(user))
            form.ai_system_ids.add(ai_system.with_user(user))
        self.assertEqual(system.mcp_server_ids, server)
        self.assertEqual(system.ai_host_ids, self.host)
        self.assertEqual(system.ai_system_ids, ai_system)
        system.write({
            "mcp_server_ids": [Command.unlink(server.id)],
            "ai_host_ids": [Command.unlink(self.host.id)],
            "ai_system_ids": [Command.unlink(ai_system.id)],
        })
        self.assertFalse(system.mcp_server_ids)
        self.assertFalse(system.ai_host_ids)
        self.assertFalse(system.ai_system_ids)
        self.assertTrue(server.exists())
        self.assertTrue(self.host.exists())
        self.assertTrue(ai_system.exists())

    def test_it_system_ai_fields_are_limited_to_ai_users(self):
        asset_user = new_test_user(
            self.env, login="it_inventory_asset_user",
            groups="base.group_user,grcbit_base.group_asset_management",
        )
        ai_user = new_test_user(
            self.env, login="it_inventory_ai_user",
            groups="base.group_user,grcbit_base.group_asset_management,grcbit_ai.group_ai",
        )
        model = self.env["it.inventory"]
        for name in ("mcp_server_ids", "ai_host_ids", "ai_system_ids"):
            self.assertNotIn(name, model.with_user(asset_user).fields_get())
            self.assertIn(name, model.with_user(ai_user).fields_get())
        view_id = self.env.ref("grcbit_base.it_inventory_form").id
        for user, visible in ((asset_user, False), (ai_user, True)):
            arch = etree.fromstring(model.with_user(user).get_view(view_id, "form")["arch"])
            for name in ("mcp_server_ids", "ai_host_ids", "ai_system_ids", "mcp_tool_ids"):
                self.assertEqual(bool(arch.xpath("//field[@name='%s']" % name)), visible)

    def test_it_system_ai_records_have_open_form_controls(self):
        arch = etree.fromstring(self.env.ref("grcbit_ai.it_inventory_form_inherit_ai").arch_db)
        for name in ("mcp_server_ids", "ai_host_ids", "ai_system_ids"):
            with self.subTest(field=name):
                lists = arch.xpath("//field[@name='%s']/list" % name)
                self.assertEqual(len(lists), 1)
                self.assertEqual(lists[0].get("editable"), "bottom")
                self.assertEqual(lists[0].get("open_form_view"), "1")
                self.assertTrue(all(field.get("readonly") == "1" for field in lists[0].xpath("./field")))

    def test_inventory_links_and_exposes_mcp_tools(self):
        inventory = self.env["it.inventory"].create({
            "name": "Tool Target Asset",
            "description": "Asset targeted by an MCP tool",
            "environment": self.env.ref("grcbit_base.it_environment_production").id,
        })
        tool = self.env["mcp.server.tool"].create({
            "name": "inspect_asset",
            "server_id": self._create_mcp_server().id,
        })
        inventory.mcp_tool_ids = [Command.link(tool.id)]
        self.assertIn(tool, inventory.ai_mcp_tool_ids)

    def test_nonnegative_values(self):
        with self.assertRaises(ValidationError):
            self.host.estimated_users = -1

    def test_retention_requires_enablement(self):
        with self.assertRaises(ValidationError):
            self.host.write({"data_retention_enabled": False, "retention_days": 30})

    def test_review_date_order(self):
        with self.assertRaises(ValidationError):
            self.host.write({"last_review_date": "2026-12-01", "next_review_date": "2026-11-01"})

    def test_connection_and_inverse_relation(self):
        server = self._create_mcp_server()
        connection = self.connection_model.create({"ai_host_id": self.host.id, "mcp_server_id": server.id,
            "enabled": True, "connection_type": "streamable_http", "authentication_type": "oauth",
            "identity_type": "user_delegated", "trust_level": "trusted", "management_scope": "commercial"})
        self.assertEqual(self.host.mcp_server_count, 1)
        self.assertIn(connection, server.ai_host_connection_ids)
        self.assertIn(self.host, server.ai_host_ids)
        connection.enabled = False
        self.assertFalse(server.ai_host_ids)
        connection.enabled = True
        connection.active = False
        self.assertFalse(server.ai_host_ids)

    def test_duplicate_connection_is_rejected(self):
        server = self._create_mcp_server()
        values = {"ai_host_id": self.host.id, "mcp_server_id": server.id, "connection_type": "streamable_http",
                  "authentication_type": "oauth", "identity_type": "user_delegated", "trust_level": "trusted",
                  "management_scope": "commercial"}
        self.connection_model.create(values)
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.connection_model.create(values)

    def test_duplicate_security_rule_code_is_rejected(self):
        rule = self.env.ref("grcbit_ai.rule_anonymous_access")
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            rule.copy({"code": rule.code})

    def test_no_auth_identity_consistency(self):
        with self.assertRaises(ValidationError):
            self.connection_model.create({"ai_host_id": self.host.id, "mcp_server_id": self._create_mcp_server().id,
                "connection_type": "streamable_http", "authentication_type": "none",
                "identity_type": "service_principal", "trust_level": "unknown", "management_scope": "unknown"})

    def test_multi_company_unique_name_environment(self):
        company = self.env["res.company"].create({"name": "Second Test Company"})
        self.host_model.create({"name": "Production Support Agent", "product": "Another Agent",
            "environment": "production", "company_id": company.id})
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.host_model.create({"name": "Production Support Agent", "product": "Duplicate Agent",
                "environment": "production", "company_id": self.env.company.id})
