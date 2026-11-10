# -*- coding: utf-8 -*-
import json

from odoo import fields, models


class McpServerScan(models.Model):
    _name = "mcp.server.scan"
    _description = "MCP Server Scan"
    _order = "scan_date desc, id desc"

    server_id = fields.Many2one("mcp.server", string="MCP Server", required=True, ondelete="cascade", index=True)
    scan_date = fields.Datetime(string="Scan Date", required=True, default=fields.Datetime.now, index=True)
    status = fields.Selection([("success", "Completed"), ("auth_required", "Authentication Required"),
                               ("failed", "Failed")], required=True, default="success", index=True)
    protocol_version = fields.Char(string="MCP Version")
    auth_type = fields.Selection([("none", "None"), ("oauth", "OAuth"), ("bearer", "Bearer Token"),
                                  ("api_key", "API Key"), ("other", "Other"), ("unknown", "Unknown")],
                                 string="Authentication Type", default="unknown")
    tools_count = fields.Integer(string="Tools")
    resources_count = fields.Integer(string="Resources")
    prompts_count = fields.Integer(string="Prompts")
    risk_score = fields.Float(string="Risk Score")
    risk_level = fields.Selection([("unknown", "Unknown"), ("low", "Low"), ("medium", "Medium"),
                                   ("high", "High"), ("critical", "Critical")], default="unknown")
    findings_json = fields.Text(string="Findings", help="JSON-encoded findings from this scan.")
    error_message = fields.Text(string="Error")

    def get_findings(self):
        self.ensure_one()
        try:
            return json.loads(self.findings_json or "[]")
        except (TypeError, ValueError):
            return []
