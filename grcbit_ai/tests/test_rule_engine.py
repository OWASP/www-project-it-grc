# -*- coding: utf-8 -*-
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
