# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AiHostMcpConnection(models.Model):
    _name = "ai.host.mcp.connection"
    _description = "AI Host MCP Connection"
    _inherit = ["mail.thread"]
    _order = "ai_host_id, sequence, mcp_server_id"
    _rec_name = "name"
    _sql_constraints = [("ai_host_mcp_server_unique", "unique(ai_host_id, mcp_server_id)",
                         "This MCP Server is already connected to this AI Host.")]

    name = fields.Char(compute="_compute_name", store=True, index=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    enabled = fields.Boolean(default=True, tracking=True)
    ai_host_id = fields.Many2one("ai.host", required=True, ondelete="cascade", index=True, tracking=True)
    mcp_server_id = fields.Many2one("mcp.server", required=True, ondelete="restrict", index=True, tracking=True)
    company_id = fields.Many2one(related="ai_host_id.company_id", store=True, index=True, readonly=True)
    environment = fields.Selection(related="ai_host_id.environment", store=True, readonly=True)
    connection_type = fields.Selection([("streamable_http", "Streamable HTTP"), ("stdio", "STDIO"),
        ("legacy_sse", "Legacy HTTP + SSE"), ("other", "Other")], required=True, default="streamable_http", tracking=True)
    authentication_type = fields.Selection([("none", "None"), ("oauth", "OAuth"), ("bearer", "Bearer Token"),
        ("api_key", "API Key"), ("client_certificate", "Client Certificate"), ("environment_secret", "Environment Secret"),
        ("service_account", "Service Account"), ("other", "Other"), ("unknown", "Unknown")], required=True, default="unknown", tracking=True)
    identity_type = fields.Selection([("user_delegated", "Delegated User Identity"), ("shared_account", "Shared Account"),
        ("service_principal", "Service Principal"), ("application_identity", "Application Identity"),
        ("local_user", "Local Operating System User"), ("anonymous", "Anonymous"), ("unknown", "Unknown")],
        required=True, default="unknown", tracking=True)
    trust_level = fields.Selection([("untrusted", "Untrusted"), ("limited", "Limited Trust"), ("trusted", "Trusted"),
        ("internal", "Internally Managed"), ("unknown", "Unknown")], required=True, default="unknown", tracking=True)
    management_scope = fields.Selection([("internal", "Internally Developed"), ("managed_service", "Managed Service"),
        ("commercial", "Commercial Third Party"), ("open_source", "Open Source"),
        ("community", "Community Maintained"), ("unknown", "Unknown")], required=True, default="unknown")
    allow_read = fields.Boolean(default=True)
    allow_write = fields.Boolean(default=False, tracking=True)
    allow_delete = fields.Boolean(default=False, tracking=True)
    allow_execute = fields.Boolean(default=False, tracking=True)
    allow_export = fields.Boolean(default=False, tracking=True)
    allowed_tools = fields.Text()
    blocked_tools = fields.Text()
    tool_allowlist_enforced = fields.Boolean(default=False, tracking=True)
    human_approval_required = fields.Boolean(default=False, tracking=True)
    sensitive_data_access = fields.Boolean(default=False, tracking=True)
    production_access = fields.Boolean(default=False, tracking=True)
    cross_boundary_access = fields.Boolean(default=False, tracking=True)
    credentials_stored_locally = fields.Boolean(default=False, tracking=True)
    secrets_manager_used = fields.Boolean(default=False)
    logging_enabled = fields.Boolean(default=False, tracking=True)
    last_review_date = fields.Date()
    approved_by_id = fields.Many2one("hr.employee", string="Approved By", tracking=True)
    approval_date = fields.Date()
    notes = fields.Text()
    mcp_risk_score = fields.Float(related="mcp_server_id.risk_score", store=True, readonly=True)
    mcp_risk_level = fields.Selection(related="mcp_server_id.risk_level", store=True, readonly=True)
    mcp_server_status = fields.Selection(related="mcp_server_id.server_status", store=True, readonly=True)
    mcp_tools_count = fields.Integer(related="mcp_server_id.tools_count", store=True, readonly=True)

    @api.depends("ai_host_id.name", "mcp_server_id.display_name")
    def _compute_name(self):
        for record in self:
            record.name = _("%(host)s → %(server)s") % {
                "host": record.ai_host_id.name or _("Unassigned Host"),
                "server": record.mcp_server_id.display_name or _("Unassigned MCP Server"),
            }

    @api.constrains("authentication_type", "identity_type")
    def _check_anonymous_identity(self):
        for record in self:
            if record.authentication_type == "none" and record.identity_type not in ("anonymous", "unknown"):
                raise ValidationError(_("A connection without authentication should use Anonymous or Unknown as its execution identity."))
