# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AiHost(models.Model):
    _name = "ai.host"
    _description = "AI Host"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "risk_score desc, name"
    _rec_name = "name"
    _check_company_auto = True
    _sql_constraints = [("ai_host_name_environment_unique", "unique(name, environment, company_id)",
                         "An AI Host with the same name and environment already exists in this company.")]

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    asset_identifier = fields.Char(index=True, copy=False)
    host_type = fields.Selection([(x, y) for x, y in [
        ("desktop", "Desktop AI Application"), ("ide", "IDE or Development Tool"),
        ("web", "Web AI Application"), ("mobile", "Mobile AI Application"),
        ("server", "Server-Side AI Application"), ("agent_platform", "AI Agent Platform"),
        ("custom", "Custom AI Application"), ("other", "Other")]], required=True, default="custom", tracking=True)
    vendor = fields.Char(index=True)
    product = fields.Char(required=True, index=True)
    version = fields.Char()
    deployment_model = fields.Selection([("saas", "SaaS"), ("cloud", "Private Cloud"),
        ("on_premise", "On-Premises"), ("desktop_local", "Local Desktop"),
        ("hybrid", "Hybrid"), ("other", "Other")], required=True, default="saas", tracking=True)
    environment = fields.Selection([("development", "Development"), ("test", "Test"),
        ("staging", "Staging"), ("production", "Production")], required=True, default="development", tracking=True)
    status = fields.Selection([("draft", "Draft"), ("active", "Active"), ("restricted", "Restricted"),
        ("suspended", "Suspended"), ("retired", "Retired")], required=True, default="draft", tracking=True)
    owner_id = fields.Many2one("hr.employee", string="Business Owner", tracking=True)
    technical_owner_id = fields.Many2one("hr.employee", tracking=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company, index=True)
    business_criticality = fields.Selection([("low", "Low"), ("medium", "Medium"), ("high", "High"),
        ("critical", "Critical")], required=True, default="medium", tracking=True)
    user_scope = fields.Selection([("single_user", "Single User"), ("team", "Internal Team"),
        ("organization", "Entire Organization"), ("customers", "Customers"), ("partners", "Partners"),
        ("public", "Public Users"), ("mixed", "Mixed Users")], required=True, default="team")
    estimated_users = fields.Integer(default=0)
    base_url = fields.Char()
    network_exposure = fields.Selection([("local", "Local Device Only"), ("internal", "Internal Network"),
        ("vpn", "VPN or Private Access"), ("internet_authenticated", "Internet with Authentication"),
        ("internet_public", "Public Internet"), ("unknown", "Unknown")], required=True, default="unknown", tracking=True)
    outbound_internet_access = fields.Boolean(tracking=True)
    inbound_api_enabled = fields.Boolean(tracking=True)
    webhook_enabled = fields.Boolean()
    authentication_type = fields.Selection([("none", "None"), ("local", "Local Accounts"), ("oauth", "OAuth or OpenID Connect"),
        ("saml", "SAML"), ("entra_id", "Microsoft Entra ID"), ("api_key", "API Key"),
        ("service_account", "Service Account"), ("mixed", "Mixed"), ("unknown", "Unknown")], required=True, default="unknown", tracking=True)
    sso_enabled = fields.Boolean()
    mfa_enabled = fields.Boolean(tracking=True)
    rbac_enabled = fields.Boolean(tracking=True)
    privileged_access = fields.Boolean(tracking=True)
    human_approval_required = fields.Boolean(tracking=True)
    model_provider = fields.Char()
    model_names = fields.Text()
    agent_count = fields.Integer(default=0)
    autonomous_actions_enabled = fields.Boolean(tracking=True)
    multi_agent_enabled = fields.Boolean()
    system_prompt_managed = fields.Boolean()
    prompt_guardrails_enabled = fields.Boolean()
    data_classification = fields.Selection([("public", "Public"), ("internal", "Internal"),
        ("confidential", "Confidential"), ("restricted", "Restricted"), ("mixed", "Mixed"),
        ("unknown", "Unknown")], required=True, default="unknown", tracking=True)
    processes_personal_data = fields.Boolean(tracking=True)
    processes_credentials = fields.Boolean(tracking=True)
    data_retention_enabled = fields.Boolean()
    retention_days = fields.Integer(default=0)
    conversation_memory_enabled = fields.Boolean(tracking=True)
    rag_enabled = fields.Boolean(tracking=True)
    rag_data_sources = fields.Text()
    filesystem_access = fields.Selection([("none", "None"), ("read", "Read"),
        ("read_write", "Read and Write"), ("unknown", "Unknown")], required=True, default="unknown", tracking=True)
    code_execution_enabled = fields.Boolean(tracking=True)
    browser_access_enabled = fields.Boolean()
    email_access_enabled = fields.Boolean()
    external_integrations = fields.Text()
    audit_logging_enabled = fields.Boolean(tracking=True)
    security_monitoring_enabled = fields.Boolean(tracking=True)
    incident_response_defined = fields.Boolean()
    last_review_date = fields.Date()
    next_review_date = fields.Date()
    mcp_connection_ids = fields.One2many("ai.host.mcp.connection", "ai_host_id", string="MCP Connections")
    mcp_server_count = fields.Integer(compute="_compute_mcp_metrics", store=True)
    enabled_mcp_server_count = fields.Integer(compute="_compute_mcp_metrics", store=True)
    critical_mcp_server_count = fields.Integer(compute="_compute_mcp_metrics", store=True)
    high_mcp_server_count = fields.Integer(compute="_compute_mcp_metrics", store=True)
    risk_score = fields.Float(readonly=True, default=0.0, tracking=True)
    risk_level = fields.Selection([("unknown", "Unknown"), ("low", "Low"), ("medium", "Medium"),
        ("high", "High"), ("critical", "Critical")], default="unknown", readonly=True, tracking=True)
    attack_surface_summary = fields.Text(readonly=True)
    # Existing module relationships retained.
    llm_model_ids = fields.Many2many("llm.model", string="LLM Models")
    mcp_client_capability_ids = fields.One2many("mcp.client.capability", "ai_host_id", string="MCP Client Capabilities")
    ai_app_ids = fields.One2many("ai.app", "ai_host_id", string="AI Applications")
    ai_use_case_ids = fields.One2many("ai.use.case", "ai_host_id", string="AI Use Cases")

    @api.depends("mcp_connection_ids.active", "mcp_connection_ids.enabled", "mcp_connection_ids.mcp_server_id",
                 "mcp_connection_ids.mcp_server_id.risk_level")
    def _compute_mcp_metrics(self):
        for host in self:
            active = host.mcp_connection_ids.filtered("active")
            servers = active.mapped("mcp_server_id")
            enabled = active.filtered("enabled").mapped("mcp_server_id")
            host.mcp_server_count = len(servers)
            host.enabled_mcp_server_count = len(enabled)
            host.critical_mcp_server_count = len(enabled.filtered(lambda server: server.risk_level == "critical"))
            host.high_mcp_server_count = len(enabled.filtered(lambda server: server.risk_level == "high"))

    def action_open_mcp_connections(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("grcbit_ai.action_ai_host_mcp_connection")
        action["domain"] = [("ai_host_id", "=", self.id)]
        action["context"] = {"default_ai_host_id": self.id, "search_default_enabled": 1}
        return action

    @api.constrains("estimated_users", "retention_days", "agent_count")
    def _check_nonnegative_values(self):
        for record in self:
            if min(record.estimated_users, record.retention_days, record.agent_count) < 0:
                raise ValidationError(_("Estimated Users, Retention Days, and AI Agents cannot be negative."))

    @api.constrains("retention_days", "data_retention_enabled")
    def _check_retention(self):
        for record in self:
            if not record.data_retention_enabled and record.retention_days > 0:
                raise ValidationError(_("Enable Data Retention before specifying a retention period."))

    @api.constrains("risk_score")
    def _check_risk_score_range(self):
        for record in self:
            if record.risk_score < 0 or record.risk_score > 100:
                raise ValidationError(_("Risk Score must be between 0 and 100."))

    @api.constrains("last_review_date", "next_review_date")
    def _check_review_dates(self):
        for record in self:
            if record.last_review_date and record.next_review_date and record.next_review_date < record.last_review_date:
                raise ValidationError(_("Next Security Review cannot be earlier than Last Security Review."))


class LlmModel(models.Model):
    _name = 'llm.model'
    _description = 'LLM Model'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(required=True)
    description = fields.Text()
    active = fields.Boolean(default=True)


class McpClientCapability(models.Model):
    _name = 'mcp.client.capability'
    _description = 'MCP Client Capability'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(required=True)
    description = fields.Text()
    active = fields.Boolean(default=True)
    ai_host_id = fields.Many2one('ai.host', required=True, ondelete='cascade')


class AiApp(models.Model):
    _name = 'ai.app'
    _description = 'AI Application'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(required=True)
    description = fields.Text()
    active = fields.Boolean(default=True)
    ai_host_id = fields.Many2one('ai.host', required=True, ondelete='cascade')


class AiUseCase(models.Model):
    _name = 'ai.use.case'
    _description = 'AI Use Case'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(required=True)
    description = fields.Text()
    ai_host_id = fields.Many2one('ai.host', required=True, ondelete='cascade')
