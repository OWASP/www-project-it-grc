# -*- coding: utf-8 -*-
import json

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ..services.mcp_scanner import McpScanner, McpScannerError


class McpServer(models.Model):
    _name = 'mcp.server'
    _description = 'MCP Server'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="MCP Server", required=True, index=True,
                       help="Friendly name used to identify this MCP Server within the organization.")
    description = fields.Text(string="Description")
    active = fields.Boolean(string="Active", default=True)
    transport = fields.Selection([("http", "HTTP"), ("stdio", "STDIO"), ("other", "Other")],
                                 string="Transport", required=True, default="http")
    endpoint_url = fields.Char(string="Endpoint URL")
    owner_id = fields.Many2one("res.users", string="Owner", tracking=True)
    third_party_id = fields.Many2one("third.party", string="Vendor", tracking=True)
    environment = fields.Selection([("development", "Development"), ("test", "Test"),
                                    ("staging", "Staging"), ("production", "Production")],
                                   string="Environment", required=True, default="development", tracking=True)
    protocol_version = fields.Char(string="MCP Version", readonly=True)
    auth_type = fields.Selection([("none", "None"), ("oauth", "OAuth"), ("bearer", "Bearer Token"),
                                  ("api_key", "API Key"), ("other", "Other"), ("unknown", "Unknown")],
                                 string="Authentication Type", default="unknown", readonly=True)
    server_status = fields.Selection([("unknown", "Unknown"), ("active", "Active"),
                                      ("unreachable", "Unreachable"), ("auth_required", "Authentication Required"),
                                      ("error", "Error"), ("scanning", "Scanning")],
                                     string="Server Status", readonly=True, default="unknown")
    tools_count = fields.Integer(string="Tools", readonly=True)
    resources_count = fields.Integer(string="Resources", readonly=True)
    prompts_count = fields.Integer(string="Prompts", readonly=True)
    risk_score = fields.Float(string="Risk Score", readonly=True, default=0.0)
    risk_level = fields.Selection([("unknown", "Unknown"), ("low", "Low"), ("medium", "Medium"),
                                   ("high", "High"), ("critical", "Critical")],
                                  string="Risk Level", compute="_compute_risk_level", store=True,
                                  help="Critical when the MCP lethal trifecta is present; otherwise, the "
                                       "level from the latest completed scan. The risk score is not changed.")
    mcp_lethal_trifecta = fields.Boolean(
        string="MCP Lethal Trifecta", compute="_compute_mcp_lethal_trifecta", store=True,
        help="True when the server's tools collectively read private data, see untrusted content, "
             "and can exfiltrate data. Archived tools are included.",
    )
    last_scan_date = fields.Datetime(string="Last Scan", readonly=True)
    scan_frequency = fields.Selection([("manual", "Manual"), ("daily", "Daily"), ("weekly", "Weekly"),
                                       ("monthly", "Monthly")], string="Scan Frequency", default="manual")
    next_scan_date = fields.Datetime(string="Next Scan", readonly=True)
    tool_ids = fields.One2many('mcp.server.tool', 'server_id', string='Tools')
    resource_ids = fields.One2many('mcp.server.resource', 'server_id', string='Resources')
    prompt_ids = fields.One2many('mcp.server.prompt', 'server_id', string='Prompts')
    scan_history_ids = fields.One2many('mcp.server.scan', 'server_id', string='Scan History')

    @api.depends("tool_ids.trifecta_scorecard_ids.read_private_data",
                 "tool_ids.trifecta_scorecard_ids.sees_untrusted_content",
                 "tool_ids.trifecta_scorecard_ids.can_exfiltrate",
                 "tool_ids.active")
    def _compute_mcp_lethal_trifecta(self):
        for server in self:
            active_tools = server.with_context(active_test=False).tool_ids.filtered("active")
            scorecards = active_tools.trifecta_scorecard_ids
            server.mcp_lethal_trifecta = (
                any(scorecards.mapped("read_private_data"))
                and any(scorecards.mapped("sees_untrusted_content"))
                and any(scorecards.mapped("can_exfiltrate"))
            )

    @api.depends("mcp_lethal_trifecta", "scan_history_ids.risk_level",
                 "scan_history_ids.status", "scan_history_ids.scan_date")
    def _compute_risk_level(self):
        for server in self:
            if server.mcp_lethal_trifecta:
                server.risk_level = "critical"
            else:
                scans = server.scan_history_ids.filtered(lambda scan: scan.status in ("success", "auth_required"))
                latest = scans.sorted(key=lambda scan: (scan.scan_date, scan.id), reverse=True)[:1]
                server.risk_level = latest.risk_level or "unknown"

    @api.constrains("tools_count", "resources_count", "prompts_count", "risk_score")
    def _check_nonnegative_metrics(self):
        for record in self:
            if min(record.tools_count, record.resources_count, record.prompts_count, record.risk_score) < 0:
                raise ValidationError(_("Server Counts and Risk Score cannot be negative."))

    def action_scan_mcp_server(self):
        self.ensure_one()
        if self.transport != "http":
            raise UserError(_("The scanner currently supports HTTP transport only."))
        if not self.endpoint_url:
            raise UserError(_("Set an Endpoint URL before scanning this MCP Server."))
        scan_date = fields.Datetime.now()
        self.write({"server_status": "scanning", "last_scan_date": scan_date})
        try:
            rule_records = self.env["mcp.security.rule"].search([("active", "=", True)],
                                                                 order="sequence, code, id")
            security_rules = [rule.to_scanner_dict() for rule in rule_records]
            result = McpScanner(self.endpoint_url.strip(), security_rules=security_rules,
                                allow_private_network=False, env=self.env).scan()
        except Exception as exc:
            self.env["mcp.server.scan"].create({"server_id": self.id, "scan_date": scan_date,
                                                "status": "failed", "error_message": str(exc)[:2000]})
            self.write({"server_status": "error"})
            if isinstance(exc, McpScannerError):
                raise UserError(_("MCP scan failed: %(error)s", error=str(exc))) from exc
            raise UserError(_("MCP scan failed: %(error)s", error=str(exc))) from exc

        tools, resources, prompts = (result.get("tools", []), result.get("resources", []),
                                     result.get("prompts", []))
        self._sync_discovered_records(self.env["mcp.server.tool"], tools)
        self._sync_discovered_records(self.env["mcp.server.resource"], resources)
        self._sync_discovered_records(self.env["mcp.server.prompt"], prompts)
        status = "auth_required" if result.get("auth_required") else "success"
        server_status = "auth_required" if result.get("auth_required") else (
            "active" if result.get("reachable") else "unreachable")
        findings = result.get("findings", [])
        history_values = {
            "server_id": self.id, "scan_date": scan_date, "status": status,
            "protocol_version": result.get("protocol_version"), "auth_type": result.get("auth_type", "unknown"),
            "tools_count": len(tools), "resources_count": len(resources), "prompts_count": len(prompts),
            "risk_score": result.get("risk_score", 0.0), "risk_level": result.get("risk_level", "unknown"),
            "findings_json": json.dumps(findings, ensure_ascii=False),
        }
        self.env["mcp.server.scan"].create(history_values)
        self.write({
            "server_status": server_status, "protocol_version": result.get("protocol_version") or self.protocol_version,
            "auth_type": result.get("auth_type", "unknown"), "tools_count": len(tools),
            "resources_count": len(resources), "prompts_count": len(prompts),
            "risk_score": result.get("risk_score", 0.0),
        })
        if hasattr(self, "message_post"):
            self.message_post(body=_(
                "MCP scan completed: %(tools)s tools, %(resources)s resources, "
                "%(prompts)s prompts; %(findings)s findings.",
                tools=len(tools), resources=len(resources), prompts=len(prompts), findings=len(findings),
            ))
        return {"type": "ir.actions.client", "tag": "display_notification", "params": {
            "title": _("MCP Scan Complete"),
            "message": _("Found %(tools)s tools, %(resources)s resources, and %(prompts)s prompts.",
                         tools=len(tools), resources=len(resources), prompts=len(prompts)),
            "type": "success" if status == "success" else "warning", "sticky": False,
        }}

    def _sync_discovered_records(self, model, records):
        for item in records:
            name = str(item.get("name") or "")[:255]
            if not name:
                continue
            values = {"name": name, "description": str(item.get("description") or "")}
            existing = model.search([("server_id", "=", self.id), ("name", "=", name)], limit=1)
            if existing:
                existing.write(values)
            else:
                values["server_id"] = self.id
                model.create(values)


class McpServerTool(models.Model):
    _name = 'mcp.server.tool'
    _description = 'MCP Server Tool'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(string='MCP Tool', required=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    server_id = fields.Many2one('mcp.server', string='MCP Server', required=True, ondelete='cascade')
    trifecta_scorecard_ids = fields.One2many('mcp.trifecta.scorecard', 'tool_id', string='Trifecta Scorecard')

    def action_open_details(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'mcp.server.tool',
            'res_id': self.id,
            'views': [(self.env.ref('grcbit_ai.mcp_server_tool_architecture_view_form').id, 'form')],
            'target': 'current',
        }

    def action_create_trifecta_scorecard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Trifecta Scorecard'),
            'res_model': 'mcp.trifecta.scorecard',
            'views': [(self.env.ref('grcbit_ai.mcp_trifecta_scorecard_view_form').id, 'form')],
            'context': {'default_tool_id': self.id},
            'target': 'new',
        }


class McpServerResource(models.Model):
    _name = 'mcp.server.resource'
    _description = 'MCP Server Resource'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    server_id = fields.Many2one('mcp.server', string='MCP Server', required=True, ondelete='cascade')


class McpServerPrompt(models.Model):
    _name = 'mcp.server.prompt'
    _description = 'MCP Server Prompt'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    server_id = fields.Many2one('mcp.server', string='MCP Server', required=True, ondelete='cascade')
