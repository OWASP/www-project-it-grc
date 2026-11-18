# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AiSystem(models.Model):
    _name = "ai.system"
    _description = "AI System"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
        index=True, tracking=True,
    )
    owner_id = fields.Many2one("hr.employee", check_company=True, tracking=True)
    third_party_id = fields.Many2one("third.party", ondelete="set null", tracking=True)
    user_qty = fields.Integer(string="User Quantity", default=0)
    status = fields.Selection(
        [("draft", "Draft"), ("active", "Active"), ("restricted", "Restricted"),
         ("retired", "Retired")],
        required=True, default="draft", tracking=True,
    )
    criticality = fields.Selection(
        [("low", "Low"), ("medium", "Medium"), ("high", "High"), ("critical", "Critical")],
        required=True, default="medium", tracking=True,
    )
    application_ids = fields.Many2many(
        "ai.application", "ai_system_application_rel", "system_id", "application_id",
        string="Applications", check_company=True,
    )
    agent_ids = fields.Many2many(
        "ai.agent", "ai_system_agent_rel", "system_id", "agent_id",
        string="AI Agents", check_company=True,
    )
    host_ids = fields.Many2many(
        "ai.host", "ai_system_host_rel", "system_id", "host_id",
        string="AI Hosts", check_company=True,
    )
    integration_ids = fields.Many2many(
        "ai.integration", "ai_system_integration_rel", "system_id", "integration_id",
        string="Integrations", check_company=True,
    )
    use_case_ids = fields.Many2many(
        "ai.use.case", "ai_system_use_case_rel", "system_id", "use_case_id",
        string="AI Use Cases",
    )
    it_inventory_ids = fields.Many2many(
        "it.inventory", "ai_system_it_inventory_rel", "system_id", "it_inventory_id",
        string="IT Inventory",
    )
    llm_model_ids = fields.Many2many(
        "llm.model", "ai_system_llm_model_rel", "system_id", "llm_model_id",
        string="LLM Models",
    )
    knowledge_source_ids = fields.Many2many(
        "ai.knowledge.source", "ai_system_knowledge_source_rel",
        "system_id", "knowledge_source_id", string="Knowledge Sources", check_company=True,
    )
    mcp_server_ids = fields.Many2many(
        "mcp.server", "ai_system_mcp_server_rel", "system_id", "server_id", string="MCP Servers",
    )
    mcp_tool_ids = fields.Many2many(
        "mcp.server.tool", "ai_system_mcp_tool_rel", "system_id", "tool_id", string="MCP Tools",
    )
    mcp_client_capability_ids = fields.Many2many(
        "mcp.client.capability", "ai_system_mcp_capability_rel",
        "system_id", "capability_id", string="MCP Client Capabilities",
    )
    ai_app_ids = fields.Many2many(
        "ai.app", "ai_system_ai_app_rel", "system_id", "app_id", string="Legacy AI Applications",
    )

    @api.constrains("user_qty")
    def _check_user_qty(self):
        for system in self:
            if system.user_qty < 0:
                raise ValidationError(_("User Quantity cannot be negative."))


class AiApplication(models.Model):
    _name = "ai.application"
    _description = "AI Application"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True,
    )
    owner_id = fields.Many2one("hr.employee", check_company=True, tracking=True)
    status = fields.Selection(
        [("development", "Development"), ("production", "Production"),
         ("suspended", "Suspended"), ("retired", "Retired")],
        required=True, default="development", tracking=True,
    )
    purpose = fields.Text()
    business_process_line_ids = fields.One2many(
        "ai.application.business.process", "application_id", string="Business Processes",
    )
    knowledge_source_ids = fields.Many2many(
        "ai.knowledge.source", "ai_application_knowledge_source_rel",
        "application_id", "knowledge_source_id", string="Knowledge Sources",
    )


class AiApplicationBusinessProcess(models.Model):
    _name = "ai.application.business.process"
    _description = "AI Application Business Process"
    _order = "application_id, business_process_id"

    name = fields.Char(compute="_compute_name", store=True)
    application_id = fields.Many2one("ai.application", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="application_id.company_id", store=True, readonly=True, index=True)
    business_process_id = fields.Many2one("business.process", required=True, ondelete="restrict", index=True)
    use_cases = fields.Text(string="Use Cases")

    @api.depends("application_id.name", "business_process_id.process_name")
    def _compute_name(self):
        for record in self:
            record.name = "%s - %s" % (
                record.application_id.name or _("New Application"),
                record.business_process_id.process_name or _("New Business Process"),
            )


class AiAgent(models.Model):
    _name = "ai.agent"
    _description = "AI Agent"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True,
    )
    owner_id = fields.Many2one("hr.employee", check_company=True, tracking=True)
    status = fields.Selection(
        [("design", "Design"), ("testing", "Testing"), ("production", "Production"),
         ("suspended", "Suspended"), ("retired", "Retired")],
        required=True, default="design", tracking=True,
    )
    autonomy_level = fields.Selection(
        [("assistive", "Assistive"), ("supervised", "Supervised"),
         ("semi_autonomous", "Semi-autonomous"), ("autonomous", "Autonomous")],
        required=True, default="supervised", tracking=True,
    )
    human_approval_required = fields.Boolean(default=True, tracking=True)
    llm_model_ids = fields.Many2many(
        "llm.model", "ai_agent_llm_model_rel", "agent_id", "llm_model_id",
        string="LLM Models",
    )
    llm_model_description = fields.Text(string="LLM Model Description")


class AiIntegration(models.Model):
    _name = "ai.integration"
    _description = "AI Integration"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True,
    )
    integration_type = fields.Selection(
        [("api", "API"), ("database", "Database"), ("file", "File System"),
         ("identity", "Identity Provider"), ("messaging", "Messaging"),
         ("mcp", "MCP"), ("other", "Other")],
        required=True, default="api", tracking=True,
    )
    third_party_id = fields.Many2one("third.party", ondelete="set null", tracking=True)
    target_it_inventory_id = fields.Many2one("it.inventory", ondelete="restrict", index=True, tracking=True)
    agent_id = fields.Many2one(
        "ai.agent", required=True, ondelete="cascade", check_company=True, index=True, tracking=True,
    )
    mcp_server_id = fields.Many2one("mcp.server", ondelete="restrict", index=True, tracking=True)
    enabled = fields.Boolean(default=True, tracking=True)
    allowed_tool_ids = fields.Many2many(
        "mcp.server.tool", "ai_integration_mcp_tool_rel", "integration_id", "tool_id",
        string="Allowed Tools",
        help="An explicit allowlist; an empty list grants no tools to this Agent.",
    )
    connection_type = fields.Selection(
        [("streamable_http", "Streamable HTTP"), ("stdio", "STDIO"),
         ("legacy_sse", "Legacy HTTP + SSE"), ("other", "Other")],
        required=True, default="streamable_http", tracking=True,
    )
    authentication_type = fields.Selection(
        [("none", "None"), ("oauth", "OAuth"), ("bearer", "Bearer Token"),
         ("api_key", "API Key"), ("client_certificate", "Client Certificate"),
         ("environment_secret", "Environment Secret"), ("service_account", "Service Account"),
         ("other", "Other"), ("unknown", "Unknown")],
        required=True, default="unknown", tracking=True,
    )
    identity_type = fields.Selection(
        [("user_delegated", "Delegated User Identity"), ("shared_account", "Shared Account"),
         ("service_principal", "Service Principal"), ("application_identity", "Application Identity"),
         ("local_user", "Local Operating System User"), ("anonymous", "Anonymous"), ("unknown", "Unknown")],
        required=True, default="unknown", tracking=True,
    )
    trust_level = fields.Selection(
        [("untrusted", "Untrusted"), ("limited", "Limited Trust"), ("trusted", "Trusted"),
         ("internal", "Internally Managed"), ("unknown", "Unknown")],
        required=True, default="unknown", tracking=True,
    )
    management_scope = fields.Selection(
        [("internal", "Internally Developed"), ("managed_service", "Managed Service"),
         ("commercial", "Commercial Third Party"), ("open_source", "Open Source"),
         ("community", "Community Maintained"), ("unknown", "Unknown")],
        required=True, default="unknown",
    )
    allow_read = fields.Boolean(default=True)
    allow_write = fields.Boolean(default=False, tracking=True)
    allow_delete = fields.Boolean(default=False, tracking=True)
    allow_execute = fields.Boolean(default=False, tracking=True)
    allow_export = fields.Boolean(default=False, tracking=True)
    allowed_tools = fields.Text()
    blocked_tools = fields.Text()
    tool_allowlist_enforced = fields.Boolean(default=False, tracking=True)
    sensitive_data_access = fields.Boolean(default=False, tracking=True)
    production_access = fields.Boolean(default=False, tracking=True)
    cross_boundary_access = fields.Boolean(default=False, tracking=True)
    credentials_stored_locally = fields.Boolean(default=False, tracking=True)
    secrets_manager_used = fields.Boolean(default=False)
    logging_enabled = fields.Boolean(default=False, tracking=True)
    last_review_date = fields.Date()
    approved_by_id = fields.Many2one("hr.employee", string="Approved By", tracking=True)
    approval_date = fields.Date()
    data_classification_id = fields.Many2one("data.classification", ondelete="set null", tracking=True)
    authentication_method = fields.Selection(
        [("none", "None"), ("oauth", "OAuth"), ("api_key", "API Key"),
         ("service_account", "Service Account"), ("other", "Other"), ("unknown", "Unknown")],
        required=True, default="unknown", tracking=True,
    )
    human_approval_required = fields.Boolean(default=True, tracking=True)

    @api.constrains("integration_type", "agent_id", "mcp_server_id", "allowed_tool_ids")
    def _check_mcp_connection(self):
        for record in self:
            if record.integration_type == "mcp" and (not record.agent_id or not record.mcp_server_id):
                raise ValidationError(_("MCP integrations require an AI Agent and an MCP Server."))
            if any(tool.server_id != record.mcp_server_id for tool in record.allowed_tool_ids):
                raise ValidationError(_("Allowed tools must belong to the MCP Server selected by this integration."))

    @api.constrains("integration_type", "authentication_type", "identity_type")
    def _check_anonymous_identity(self):
        for record in self:
            if (
                record.integration_type == "mcp" and record.authentication_type == "none"
                and record.identity_type not in ("anonymous", "unknown")
            ):
                raise ValidationError(_("A connection without authentication should use Anonymous or Unknown as its execution identity."))


class AiKnowledgeSource(models.Model):
    _name = "ai.knowledge.source"
    _description = "AI Knowledge Source"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True,
    )
    source_type = fields.Selection(
        [("database", "Database"), ("document_store", "Document Store"),
         ("file_store", "File Store"), ("api", "API"), ("web", "Web"),
         ("mcp", "MCP"), ("other", "Other")],
        required=True, default="document_store", tracking=True,
    )
    data_inventory_ids = fields.Many2many(
        "data.inventory", "ai_knowledge_source_data_inventory_rel",
        "knowledge_source_id", "data_inventory_id", string="Data Inventory",
    )
    source_it_inventory_id = fields.Many2one("it.inventory", ondelete="restrict", index=True)
    third_party_id = fields.Many2one("third.party", ondelete="set null")
    vector_store_used = fields.Boolean(default=False, tracking=True)
    retention_policy = fields.Text()
    notes = fields.Text()


class LlmModelArchitecture(models.Model):
    _inherit = "llm.model"

    provider = fields.Many2one("third.party", string="Provider", ondelete="set null", index=True, tracking=True)
    version = fields.Char()
    hosting_type = fields.Selection(
        [("provider_hosted", "Provider Hosted"), ("cloud_hosted", "Cloud Hosted"),
         ("self_hosted", "Self Hosted"), ("local", "Local"), ("hybrid", "Hybrid")],
        tracking=True,
        help=_(
            "Provider Hosted: The provider operates the model and its infrastructure.\n"
            "Cloud Hosted: Your organization deploys or consumes the model within a contracted cloud service.\n"
            "Self Hosted: Your organization operates the model on its own infrastructure.\n"
            "Local: The model runs directly on the device.\n"
            "Hybrid: Part of the architecture or model is distributed across environments."
        ),
    )
    approved_for_use = fields.Boolean(default=False, tracking=True)
    contract_reference = fields.Char()
    data_used_for_training = fields.Boolean(default=False, tracking=True)
    data_retention_notes = fields.Text()


class McpServerToolGovernance(models.Model):
    _inherit = "mcp.server.tool"

    tool_type = fields.Selection(
        [("read", "Read"), ("write", "Write"), ("execute", "Execute"),
         ("administrative", "Administrative"), ("other", "Other")],
        required=True, default="other", tracking=True,
    )
    target_it_inventory_ids = fields.Many2many(
        "it.inventory", "mcp_tool_it_inventory_rel", "tool_id", "it_inventory_id",
        string="Target IT Inventory",
    )
    business_process_ids = fields.Many2many(
        "business.process", "mcp_tool_business_process_rel", "tool_id",
        "business_process_id", string="Business Processes",
    )
    approval_required = fields.Boolean(default=False, tracking=True)


class RiskFactorAiSystem(models.Model):
    _inherit = "risk.factor"

    risk_assessment_type = fields.Selection(
        selection_add=[("ai_system", "AI System")],
        ondelete={"ai_system": "set null"},
    )
    ai_system_id = fields.Many2one(
        "ai.system", string="AI System", tracking=True, groups="grcbit_ai.group_ai",
    )
