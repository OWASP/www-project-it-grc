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
    _name_environment_unique = models.Constraint(
        "UNIQUE(name, it_environment_id, company_id)",
        "An AI Host with the same name and environment already exists in this company.",
    )

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    asset_identifier = fields.Char(index=True, copy=False)
    host_type = fields.Selection([(x, y) for x, y in [
        ("desktop", "Desktop AI Application"), ("ide", "IDE or Development Tool"),
        ("web", "Web AI Application"), ("mobile", "Mobile AI Application"),
        ("server", "Server-Side AI Application"), ("agent_platform", "AI Agent Platform"),
        ("custom", "Custom AI Application"), ("other", "Other")]], required=True, default="custom", tracking=True)
    third_party_id = fields.Many2one("third.party", string="Vendor", ondelete="set null", tracking=True)
    product = fields.Char(required=True, index=True)
    version = fields.Char()
    deployment_model = fields.Selection([("saas", "SaaS"), ("cloud", "Private Cloud"),
        ("on_premise", "On-Premises"), ("desktop_local", "Local Desktop"),
        ("hybrid", "Hybrid"), ("other", "Other")], required=True, default="saas", tracking=True)
    it_environment_id = fields.Many2one(
        "it.environment", string="Environment", ondelete="restrict", required=True, tracking=True,
        default=lambda self: self.env.ref("grcbit_base.it_environment_development", raise_if_not_found=False),
    )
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
    risk_score = fields.Float(readonly=True, default=0.0, tracking=True)
    risk_level = fields.Selection([("unknown", "Unknown"), ("low", "Low"), ("medium", "Medium"),
        ("high", "High"), ("critical", "Critical")], default="unknown", readonly=True, tracking=True)
    attack_surface_summary = fields.Text(readonly=True)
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


class AiApp(models.Model):
    _name = 'ai.app'
    _description = 'AI Application'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(required=True)
    description = fields.Text()
    active = fields.Boolean(default=True)


class AiUseCase(models.Model):
    _name = 'ai.use.case'
    _description = 'AI Use Case'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(required=True)
    description = fields.Text()
    business_process_ids = fields.Many2many(
        'business.process', 'ai_use_case_business_process_rel', 'use_case_id',
        'business_process_id', string='Business Processes',
    )
    risk_id = fields.Many2one('risk.level', string='Risk', ondelete='restrict')
    risk_value = fields.Integer(related='risk_id.value')
    data_inventory_ids = fields.Many2many(
        'data.inventory', 'ai_use_case_data_inventory_rel', 'use_case_id',
        'data_inventory_id', string='Data Inventory',
    )
