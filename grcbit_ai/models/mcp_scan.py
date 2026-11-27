# -*- coding: utf-8 -*-
import json

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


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
    finding_ids = fields.One2many("mcp.server.finding", "scan_id", string="Findings")
    error_message = fields.Text(string="Error")

    @api.constrains("tools_count", "resources_count", "prompts_count", "risk_score")
    def _check_nonnegative_metrics(self):
        for record in self:
            if min(record.tools_count, record.resources_count, record.prompts_count, record.risk_score) < 0:
                raise ValidationError(_("Scan Counts and Risk Score cannot be negative."))

    @api.model_create_multi
    def create(self, vals_list):
        scans = super().create(vals_list)
        scans._create_findings_from_json()
        return scans

    def _create_findings_from_json(self):
        values = []
        for scan in self:
            if not scan.findings_json:
                continue
            try:
                findings = json.loads(scan.findings_json)
            except (TypeError, ValueError) as exc:
                raise ValidationError(_("Invalid findings JSON for scan %(scan)s: %(error)s") % {
                    "scan": scan.id, "error": str(exc),
                }) from exc
            if not isinstance(findings, list) or any(not isinstance(item, dict) for item in findings):
                raise ValidationError(_("Findings for scan %s must be a list of objects.") % scan.id)
            for finding in findings:
                rule_id = finding.get("rule_id")
                rule = self.env["mcp.security.rule"].browse(rule_id).exists() if isinstance(rule_id, int) else False
                values.append({
                    "scan_id": scan.id,
                    "rule_id": rule.id if rule else False,
                    "code": finding.get("code"),
                    "title": finding.get("title"),
                    "severity": finding.get("severity"),
                    "category": finding.get("category"),
                    "target": finding.get("target"),
                    "object_name": finding.get("object_name"),
                    "matched_patterns": json.dumps(finding.get("matched_patterns", []), ensure_ascii=False),
                    "evidence": finding.get("evidence"),
                    "recommendation": finding.get("recommendation"),
                    "risk_weight": finding.get("risk_weight") or 0.0,
                    "tags": finding.get("tags"),
                })
        if values:
            self.env["mcp.server.finding"].create(values)

    def action_manage_findings(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Scan Findings"),
            "res_model": "mcp.server.finding",
            "view_mode": "list,form",
            "domain": [("scan_id", "=", self.id)],
            "context": {"create": False},
        }

    def get_findings(self):
        self.ensure_one()
        try:
            return json.loads(self.findings_json or "[]")
        except (TypeError, ValueError):
            return []


class McpServerFinding(models.Model):
    _name = "mcp.server.finding"
    _description = "MCP Server Scan Finding"
    _rec_name = "title"
    _order = "id"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    scan_id = fields.Many2one("mcp.server.scan", required=True, ondelete="cascade", index=True, readonly=True)
    server_id = fields.Many2one(related="scan_id.server_id", store=True, index=True, readonly=True)
    scan_date = fields.Datetime(related="scan_id.scan_date", store=True, index=True, readonly=True)
    rule_id = fields.Many2one("mcp.security.rule", string="Security Rule", ondelete="set null", readonly=True)
    code = fields.Char(string="Rule Code", readonly=True)
    title = fields.Char(readonly=True)
    severity = fields.Selection([
        ("info", "Informational"), ("low", "Low"), ("medium", "Medium"),
        ("high", "High"), ("critical", "Critical"),
    ], readonly=True)
    category = fields.Selection([
        ("authentication", "Authentication"), ("authorization", "Authorization"),
        ("oauth", "OAuth"), ("tool_permissions", "Tool Permissions"),
        ("tool_poisoning", "Tool Poisoning"), ("resource_exposure", "Resource Exposure"),
        ("prompt_security", "Prompt Security"), ("data_exposure", "Data Exposure"),
        ("transport_security", "Transport Security"), ("configuration", "Configuration"),
        ("other", "Other"),
    ], readonly=True)
    target = fields.Selection([
        ("server", "MCP Server"), ("authentication", "Authentication"), ("tool", "Tool"),
        ("resource", "Resource"), ("prompt", "Prompt"),
    ], readonly=True)
    object_name = fields.Char(readonly=True)
    matched_patterns = fields.Text(readonly=True, help="JSON-encoded patterns matched by the rule.")
    evidence = fields.Text(readonly=True)
    recommendation = fields.Text(readonly=True)
    risk_weight = fields.Float(readonly=True)
    tags = fields.Char(readonly=True)
    remediation_status = fields.Selection([
        ("open", "Open"), ("in_progress", "In Progress"), ("resolved", "Resolved"),
    ], required=True, default="open", index=True, tracking=True)
    remediation_owner_id = fields.Many2one("res.users", string="Remediation Owner", tracking=True)
    remediation_notes = fields.Text(string="Remediation Notes", tracking=True)

    @api.constrains("risk_weight")
    def _check_risk_weight_nonnegative(self):
        if any(record.risk_weight < 0 for record in self):
            raise ValidationError(_("Risk Weight cannot be negative."))
