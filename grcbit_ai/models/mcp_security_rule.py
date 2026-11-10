# -*- coding: utf-8 -*-
import re

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class McpSecurityRule(models.Model):
    _name = "mcp.security.rule"
    _description = "MCP Security Rule"
    _order = "sequence, code, id"
    _rec_name = "title"

    _sql_constraints = [
        ("mcp_security_rule_code_unique", "unique(code)", "The MCP security rule code must be unique."),
    ]

    active = fields.Boolean(default=True, help="Inactive rules are retained but are not evaluated.")
    sequence = fields.Integer(default=10)
    code = fields.Char(required=True, index=True, copy=False)
    title = fields.Char(required=True, translate=True)
    description = fields.Text(translate=True)
    category = fields.Selection([
        ("authentication", "Authentication"), ("authorization", "Authorization"),
        ("oauth", "OAuth"), ("tool_permissions", "Tool Permissions"),
        ("tool_poisoning", "Tool Poisoning"), ("resource_exposure", "Resource Exposure"),
        ("prompt_security", "Prompt Security"), ("data_exposure", "Data Exposure"),
        ("transport_security", "Transport Security"), ("configuration", "Configuration"),
        ("other", "Other"),
    ], required=True, default="configuration", index=True)
    severity = fields.Selection([
        ("info", "Informational"), ("low", "Low"), ("medium", "Medium"),
        ("high", "High"), ("critical", "Critical"),
    ], required=True, default="medium", index=True)
    target = fields.Selection([
        ("server", "MCP Server"), ("authentication", "Authentication"), ("tool", "Tool"),
        ("resource", "Resource"), ("prompt", "Prompt"),
    ], required=True, default="tool", index=True)
    search_scope = fields.Selection([
        ("all", "All Available Fields"), ("name", "Name Only"),
        ("description", "Description Only"), ("schema", "Schema Only"), ("uri", "URI Only"),
    ], required=True, default="all")
    match_type = fields.Selection([
        ("contains", "Contains Text"), ("word", "Complete Word"),
        ("regex", "Regular Expression"), ("server_condition", "Server Condition"),
    ], required=True, default="contains")
    match_mode = fields.Selection([("any", "Match Any Pattern"), ("all", "Match All Patterns")],
                                  required=True, default="any")
    patterns = fields.Text(help="One pattern per line. Regex rules are admin-defined; scanned text is capped at 64 KiB.")
    server_condition = fields.Selection([
        ("anonymous_access", "Anonymous Access"), ("authentication_required", "Authentication Required"),
        ("no_ssl", "HTTP Without TLS"), ("unknown_authentication", "Unknown Authentication"),
        ("no_tools", "No Tools Discovered"), ("no_protocol_version", "Protocol Version Not Detected"),
    ])
    evidence_template = fields.Text(required=True, translate=True)
    recommendation = fields.Text(required=True, translate=True)
    risk_weight = fields.Float(required=True, default=5.0)
    max_findings = fields.Integer(default=0)
    stop_after_match = fields.Boolean(default=False)
    tags = fields.Char()

    @api.constrains("patterns", "match_type")
    def _check_patterns(self):
        for record in self:
            if record.match_type == "server_condition":
                continue
            patterns = record.get_pattern_list()
            if not patterns:
                raise ValidationError(_("At least one pattern is required for this match type."))
            for pattern in patterns:
                if len(pattern) > 500:
                    raise ValidationError(_("Patterns must not exceed 500 characters."))
                if record.match_type == "regex":
                    try:
                        re.compile(pattern)
                    except re.error as exc:
                        raise ValidationError(_("Invalid regular expression '%(pattern)s': %(error)s") % {
                            "pattern": pattern, "error": exc,
                        }) from exc

    @api.constrains("server_condition", "match_type")
    def _check_server_condition(self):
        for record in self:
            if record.match_type == "server_condition" and not record.server_condition:
                raise ValidationError(_("A server condition is required for this match type."))
            if record.match_type != "server_condition" and record.server_condition:
                raise ValidationError(_("Server Condition is only valid for Server Condition rules."))

    @api.constrains("risk_weight", "max_findings")
    def _check_numeric_values(self):
        for record in self:
            if record.risk_weight < 0:
                raise ValidationError(_("Risk Weight cannot be negative."))
            if record.max_findings < 0:
                raise ValidationError(_("Maximum Findings cannot be negative."))

    def get_pattern_list(self):
        self.ensure_one()
        return [line.strip() for line in (self.patterns or "").splitlines() if line.strip()]

    def to_scanner_dict(self):
        self.ensure_one()
        return {
            "id": self.id, "code": self.code, "title": self.title,
            "description": self.description or "", "category": self.category,
            "severity": self.severity, "target": self.target,
            "search_scope": self.search_scope, "match_type": self.match_type,
            "match_mode": self.match_mode, "patterns": self.get_pattern_list(),
            "server_condition": self.server_condition, "evidence_template": self.evidence_template,
            "recommendation": self.recommendation, "risk_weight": self.risk_weight,
            "max_findings": self.max_findings, "stop_after_match": self.stop_after_match,
            "tags": self.tags or "",
        }
