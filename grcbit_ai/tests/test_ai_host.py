# -*- coding: utf-8 -*-
from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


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

    def test_create_ai_host(self):
        self.assertEqual(self.host.environment, "production")
        self.assertEqual(self.host.mcp_server_count, 0)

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
