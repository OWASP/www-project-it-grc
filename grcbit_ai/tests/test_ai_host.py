from psycopg2 import IntegrityError
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user


@tagged("post_install", "-at_install")
class TestAiHostInventory(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.production = cls.env.ref("grcbit_base.it_environment_production")
        cls.host = cls.env["ai.host"].create({
            "name": "Production Support Agent", "product": "Internal Support Agent",
            "it_environment_id": cls.production.id,
        })

    def test_host_vendor_and_environment(self):
        vendor = self.env["third.party"].create({"name": "Vendor", "description": "Service provider"})
        self.host.third_party_id = vendor
        self.assertEqual(self.host.it_environment_id, self.production)
        fields = self.host.fields_get(["third_party_id", "it_environment_id"])
        self.assertEqual(fields["third_party_id"]["string"], "Vendor")
        self.assertEqual(fields["it_environment_id"]["string"], "Environment")

    def test_server_vendor_and_archive(self):
        vendor = self.env["third.party"].create({"name": "MCP Vendor", "description": "Service provider"})
        server = self.env["mcp.server"].create({"name": "Vendor MCP", "third_party_id": vendor.id})
        server.action_archive()
        self.assertFalse(server.active)
        server.action_unarchive()
        self.assertEqual(server.third_party_id, vendor)

    def test_it_inventory_has_no_inverse_ai_relations(self):
        fields = self.env["it.inventory"].fields_get()
        for name in ("mcp_server_ids", "ai_host_ids", "ai_system_ids", "mcp_tool_ids", "ai_application_ids"):
            self.assertNotIn(name, fields)

    def test_ai_user_can_read_but_not_create_vendors(self):
        user = new_test_user(self.env, login="mcp_ai_vendor_user", groups="base.group_user,grcbit_ai.group_ai")
        vendors = self.env["third.party"].with_user(user)
        self.assertTrue(vendors.has_access("read"))
        self.assertFalse(vendors.has_access("create"))

    def test_nonnegative_values(self):
        with self.assertRaises(ValidationError):
            self.host.estimated_users = -1

    def test_retention_requires_enablement(self):
        with self.assertRaises(ValidationError):
            self.host.write({"data_retention_enabled": False, "retention_days": 30})

    def test_review_date_order(self):
        with self.assertRaises(ValidationError):
            self.host.write({"last_review_date": "2026-12-01", "next_review_date": "2026-11-01"})

    def test_integration_can_use_the_new_authentication_fields(self):
        agent = self.env["ai.agent"].create({"name": "Agent"})
        server = self.env["mcp.server"].create({"name": "MCP"})
        integration = self.env["ai.integration"].create({
            "name": "MCP integration", "integration_type": "mcp",
            "agent_ids": [(4, agent.id)], "mcp_server_id": server.id,
            "authentication_type": "none", "identity_type": "service_account",
        })
        self.assertEqual(integration.identity_type, "service_account")

    def test_duplicate_security_rule_code_is_rejected(self):
        rule = self.env.ref("grcbit_ai.rule_anonymous_access")
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            rule.copy({"code": rule.code})

    def test_multi_company_unique_name_environment(self):
        company = self.env["res.company"].create({"name": "Second Test Company"})
        self.env["ai.host"].create({
            "name": self.host.name, "product": "Another Agent",
            "it_environment_id": self.production.id, "company_id": company.id,
        })
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["ai.host"].create({
                "name": self.host.name, "product": "Duplicate Agent",
                "it_environment_id": self.production.id, "company_id": self.env.company.id,
            })
