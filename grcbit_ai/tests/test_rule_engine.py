# -*- coding: utf-8 -*-
import json
import unittest

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase

from ..services.rule_engine import McpRuleEngine
from ..services.mcp_scanner import McpScanner


class TestMcpRuleEngine(unittest.TestCase):
    def setUp(self):
        self.context = {"endpoint_url": "https://mcp.example", "reachable": True,
                        "auth_required": False, "auth_type": "none", "protocol_version": "2025-03-26",
                        "tools": [], "resources": [], "prompts": []}

    def rule(self, **updates):
        rule = {"target": "tool", "search_scope": "all", "match_type": "contains",
                "match_mode": "any", "patterns": ["secret"], "code": "TEST", "title": "Test",
                "severity": "low", "category": "other", "risk_weight": 1,
                "evidence_template": "{object_name}: {matched_patterns}", **updates}
        return rule

    def test_contains_case_insensitive_and_word_boundaries(self):
        self.context["tools"] = [{"name": "SECRET_agent"}, {"name": "secretary"}]
        self.assertEqual(len(McpRuleEngine([self.rule()]).evaluate(self.context)), 2)
        self.assertEqual(len(McpRuleEngine([self.rule(match_type="word", patterns=["secret"])]).evaluate(self.context)), 1)

    def test_regex_and_match_mode_all(self):
        self.context["tools"] = [{"name": "read-secret"}]
        self.assertEqual(len(McpRuleEngine([self.rule(match_type="regex", patterns=[r"read.*secret"])]).evaluate(self.context)), 1)
        rule = self.rule(match_mode="all", patterns=["read", "secret"])
        self.assertEqual(len(McpRuleEngine([rule]).evaluate(self.context)), 1)
        rule["patterns"] = ["read", "missing"]
        self.assertFalse(McpRuleEngine([rule]).evaluate(self.context))

    def test_limits_and_stop_after_match(self):
        self.context["tools"] = [{"name": "secret-a"}, {"name": "secret-b"}, {"name": "secret-c"}]
        engine = McpRuleEngine([self.rule(max_findings=2)])
        self.assertEqual(len(engine.evaluate(self.context)), 2)
        engine = McpRuleEngine([self.rule(stop_after_match=True)])
        self.assertEqual(len(engine.evaluate(self.context)), 1)

    def test_tool_fields_scopes_and_resource_prompt_metadata(self):
        self.context["tools"] = [{"name": "ordinary", "description": "ordinary", "inputSchema": {"api_secret": True}}]
        self.assertEqual(len(McpRuleEngine([self.rule()]).evaluate(self.context)), 1)
        self.context["resources"] = [{"name": "ordinary", "description": "ordinary", "uriTemplate": "file://secret",
                                       "schema": {"secret": True}}]
        self.context["prompts"] = [{"name": "ordinary", "description": "ordinary", "arguments": {"secret": True}}]
        for target in ("resource", "prompt"):
            self.assertEqual(len(McpRuleEngine([self.rule(target=target)]).evaluate(self.context)), 1)

    def test_server_conditions_and_https(self):
        rule = self.rule(target="authentication", match_type="server_condition",
                         server_condition="anonymous_access")
        self.assertEqual(len(McpRuleEngine([rule]).evaluate(self.context)), 1)
        self.context["reachable"] = False
        self.assertFalse(McpRuleEngine([rule]).evaluate(self.context))
        no_ssl = self.rule(target="server", match_type="server_condition", server_condition="no_ssl")
        self.assertFalse(McpRuleEngine([no_ssl]).evaluate(self.context))
        self.context["endpoint_url"] = "http://mcp.example"
        self.assertEqual(len(McpRuleEngine([no_ssl]).evaluate(self.context)), 1)
        auth = self.rule(target="server", match_type="server_condition", server_condition="authentication_required")
        self.assertFalse(McpRuleEngine([auth]).evaluate(self.context))

    def test_risk_sums_and_caps(self):
        self.assertEqual(McpScanner._calculate_risk([{"risk_weight": 30}, {"risk_weight": 80}]), (100.0, "critical"))


class TestMcpSecurityRuleModel(TransactionCase):
    def test_invalid_regex_rejected(self):
        with self.assertRaises(ValidationError):
            self.env["mcp.security.rule"].create({
                "code": "TEST-INVALID-REGEX", "title": "Invalid regex", "category": "other",
                "severity": "low", "target": "tool", "match_type": "regex", "patterns": "[",
                "evidence_template": "Evidence", "recommendation": "Review",
            })


class TestMcpServerFindingModel(TransactionCase):
    def setUp(self):
        super().setUp()
        self.server = self.env["mcp.server"].create({"name": "Finding Test Server"})

    def test_findings_are_mapped_and_remediated_per_scan(self):
        findings = [{
            "rule_id": False, "code": "TEST-001", "title": "Test finding",
            "severity": "high", "category": "configuration", "target": "tool",
            "object_name": "example_tool", "matched_patterns": ["password", "token"],
            "evidence": "Sensitive input fields", "recommendation": "Review tool inputs.",
            "risk_weight": 10, "tags": "secrets",
        }]
        scan_model = self.env["mcp.server.scan"]
        first_scan = scan_model.create({
            "server_id": self.server.id, "findings_json": json.dumps(findings),
        })
        second_scan = scan_model.create({
            "server_id": self.server.id, "findings_json": json.dumps(findings),
        })

        first_finding = first_scan.finding_ids
        second_finding = second_scan.finding_ids
        self.assertEqual(len(first_finding), 1)
        self.assertEqual(first_finding.server_id, self.server)
        self.assertEqual(first_finding.scan_date, first_scan.scan_date)
        self.assertEqual(first_finding.code, "TEST-001")
        self.assertEqual(first_finding.object_name, "example_tool")
        self.assertEqual(first_finding.matched_patterns, '["password", "token"]')
        first_finding.write({"remediation_status": "resolved", "remediation_notes": "Updated tool schema."})
        self.assertEqual(first_finding.remediation_status, "resolved")
        self.assertEqual(second_finding.remediation_status, "open")

    def test_invalid_findings_json_is_rejected(self):
        with self.assertRaises(ValidationError):
            with self.cr.savepoint():
                self.env["mcp.server.scan"].create({
                    "server_id": self.server.id, "findings_json": '{"not": "a list"}',
                })
