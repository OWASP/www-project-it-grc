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
        string="Integrations",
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

    name = fields.Char(
        string="Agent Name",
        required=True,
        index=True,
        tracking=True,
        help=(
            "Name used to identify the AI Agent. "
            "Example: Procurement Agent, SOC Analysis Agent, "
            "or Customer Support Agent."
        ),
    )
    description = fields.Text(
        string="Description",
        help=(
            "High-level description of the AI Agent and the function "
            "it performs within the AI System."
        ),
    )
    active = fields.Boolean(
        string="Active",
        default=True,
        tracking=True,
        help="Indicates whether the AI Agent is currently active.",
    )
    agent_type = fields.Selection(
        [
            ("assistant", "Assistant"),
            ("orchestrator", "Orchestrator"),
            ("specialized", "Specialized Agent"),
            ("supervisor", "Supervisor Agent"),
            ("worker", "Worker Agent"),
            ("autonomous", "Autonomous Agent"),
            ("other", "Other"),
        ],
        string="Agent Type",
        required=True,
        default="assistant",
        tracking=True,
        help="Functional type of the AI Agent within the architecture.",
    )
    role = fields.Char(
        string="Agent Role",
        help=(
            "Specific functional role performed by the AI Agent. "
            "Example: Contract Reviewer, Procurement Assistant, "
            "or Security Event Analyst."
        ),
    )
    goal = fields.Text(
        string="Agent Goal",
        help="Primary objective the AI Agent is expected to accomplish.",
    )
    instructions_summary = fields.Text(
        string="Instructions Summary",
        help=(
            "High-level summary of the instructions governing the "
            "agent's behavior. Do not store sensitive system prompts, "
            "credentials, secrets, or confidential prompt content."
        ),
    )
    autonomy_level = fields.Selection(
        [
            ("none", "No Autonomy"),
            ("assistive", "Assistive"),
            ("recommendation", "Recommendation"),
            ("supervised_action", "Supervised Action"),
            ("conditional_autonomy", "Conditional Autonomy"),
            ("high_autonomy", "High Autonomy"),
        ],
        string="Autonomy Level",
        required=True,
        default="assistive",
        tracking=True,
        help=(
            "Level of independence granted to the AI Agent. "
            "Assistive agents provide support only; Recommendation agents "
            "recommend actions; Supervised Action agents can act with human "
            "approval; Conditional Autonomy agents can act independently "
            "under defined conditions; High Autonomy agents can perform "
            "significant actions with limited human intervention."
        ),
    )
    human_oversight_required = fields.Boolean(
        string="Human Oversight Required",
        default=True,
        tracking=True,
        help=(
            "Indicates whether the AI Agent requires defined human "
            "supervision during its operation."
        ),
    )
    memory_enabled = fields.Boolean(
        string="Memory Enabled",
        default=False,
        tracking=True,
        help=(
            "Indicates whether the AI Agent maintains information from "
            "previous interactions or activities."
        ),
    )
    memory_type = fields.Selection(
        [
            ("none", "None"),
            ("session", "Session"),
            ("conversation", "Conversation"),
            ("persistent", "Persistent"),
            ("vector", "Vector"),
            ("external", "External"),
        ],
        string="Memory Type",
        default="none",
        tracking=True,
        help=(
            "Type of memory used by the AI Agent. Persistent and external "
            "memory may retain information beyond an individual session."
        ),
    )
    internet_access_enabled = fields.Boolean(
        string="Internet Access",
        default=False,
        tracking=True,
        help=(
            "Indicates whether the AI Agent can access Internet resources "
            "as part of its operation."
        ),
    )
    code_execution_enabled = fields.Boolean(
        string="Code Execution",
        default=False,
        tracking=True,
        help=(
            "Indicates whether the AI Agent can generate and execute code "
            "within an execution environment."
        ),
    )
    browser_access_enabled = fields.Boolean(
        string="Browser Access",
        default=False,
        tracking=True,
        help="Indicates whether the AI Agent can use or control a web browser.",
    )
    owner_id = fields.Many2one(
        "hr.employee",
        string="Business Owner",
        tracking=True,
        help=(
            "Person accountable for the business purpose and appropriate "
            "use of the AI Agent."
        ),
    )
    technical_owner_id = fields.Many2one(
        "hr.employee",
        string="Technical Owner",
        tracking=True,
        help=(
            "Person responsible for the technical implementation, "
            "configuration, operation, or maintenance of the AI Agent."
        ),
    )
    notes = fields.Text(
        string="Notes",
        help="Additional information about the AI Agent.",
    )
    llm_model_line_ids = fields.One2many(
        "ai.agent.llm.model", "agent_id", string="LLM Models",
    )
    integration_ids = fields.One2many(
        "ai.integration", "agent_id", string="Integrations",
    )


class AiAgentLlmModel(models.Model):
    _name = "ai.agent.llm.model"
    _description = "AI Agent LLM Model"
    _order = "agent_id, llm_model_id"

    agent_id = fields.Many2one(
        "ai.agent", string="AI Agent", required=True, ondelete="cascade", index=True,
    )
    llm_model_id = fields.Many2one(
        "llm.model", string="LLM Model", required=True, ondelete="restrict", index=True,
    )
    description = fields.Text(
        string="Description",
        help="Describe how this AI Agent uses the selected LLM model.",
    )

    _sql_constraints = [
        (
            "agent_llm_model_unique",
            "unique(agent_id, llm_model_id)",
            "An LLM model can only be linked once to the same AI Agent.",
        ),
    ]


class AiIntegration(models.Model):
    _name = "ai.integration"
    _description = "AI Agent Integration"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    # Identification
    name = fields.Char(
        string="Integration Name",
        required=True,
        index=True,
        tracking=True,
        help=(
            "Descriptive name used to identify the integration. "
            "Examples: Odoo MCP Connection, Salesforce REST API, "
            "or ServiceNow Connector."
        ),
    )
    description = fields.Text(
        string="Description",
        help=(
            "High-level description of how the AI Agent uses this "
            "integration and the capability it provides."
        ),
    )
    active = fields.Boolean(
        string="Active",
        default=True,
        tracking=True,
        help="Indicates whether this integration is currently active.",
    )

    # Source
    agent_id = fields.Many2one(
        "ai.agent",
        string="AI Agent",
        required=True,
        ondelete="cascade",
        index=True,
        tracking=True,
        help=(
            "AI Agent that uses this integration to access an external "
            "system, service, tool, data source, or other capability."
        ),
    )

    # Connection Type
    integration_type = fields.Selection(
        [
            ("mcp", "MCP"),
            ("rest_api", "REST API"),
            ("graphql", "GraphQL"),
            ("soap", "SOAP"),
            ("sdk", "SDK"),
            ("database", "Database"),
            ("connector", "Connector"),
            ("plugin", "Plugin"),
            ("function_calling", "Function Calling"),
            ("webhook", "Webhook"),
            ("message_queue", "Message Queue"),
            ("a2a", "Agent-to-Agent"),
            ("file", "File / File System"),
            ("other", "Other"),
        ],
        string="Integration Type",
        required=True,
        tracking=True,
        help=(
            "Technology or mechanism used by the AI Agent to communicate "
            "with the external component."
        ),
    )

    # Destination
    mcp_server_id = fields.Many2one(
        "mcp.server",
        string="MCP Server",
        ondelete="restrict",
        tracking=True,
        help=(
            "MCP Server used by this integration. Select this field only "
            "for MCP integrations. Endpoint, transport, protocol, tools, "
            "resources, prompts and scan results are maintained in the "
            "MCP Server record and must not be duplicated here."
        ),
    )
    target_it_inventory_id = fields.Many2one(
        "it.inventory",
        string="Target System",
        ondelete="restrict",
        tracking=True,
        help=(
            "Enterprise application, service, database, platform, or "
            "technology asset accessed through this integration."
        ),
    )

    # Purpose
    purpose = fields.Text(
        string="Purpose",
        help=(
            "Business or operational purpose of the integration. "
            "Describe what the AI Agent uses this connection for."
        ),
    )

    # Access
    access_level = fields.Selection(
        [
            ("read", "Read Only"),
            ("read_write", "Read and Write"),
            ("execute", "Execute Actions"),
            ("privileged", "Privileged"),
            ("custom", "Custom"),
            ("unknown", "Unknown"),
        ],
        string="Access Level",
        required=True,
        default="unknown",
        tracking=True,
        help=(
            "Highest level of access available to the AI Agent through "
            "this integration. This is a high-level classification and "
            "does not replace detailed permissions maintained by the "
            "target system or MCP Server."
        ),
    )
    custom_access_description = fields.Text(
        string="Custom Access Description",
        help=(
            "Describe the effective access when the predefined access "
            "levels do not adequately represent this integration."
        ),
    )

    # Identity and Authentication
    identity_type = fields.Selection(
        [
            ("user_delegated", "User Delegated"),
            ("agent_identity", "Agent Identity"),
            ("service_account", "Service Account"),
            ("application_identity", "Application Identity"),
            ("shared_identity", "Shared Identity"),
            ("anonymous", "Anonymous"),
            ("unknown", "Unknown"),
        ],
        string="Identity Type",
        required=True,
        default="unknown",
        tracking=True,
        help=(
            "Type of identity used when the AI Agent accesses the target. "
            "This identifies whether actions run with the user's permissions "
            "or with an independent technical identity."
        ),
    )
    authentication_type = fields.Selection(
        [
            ("oauth", "OAuth / OIDC"),
            ("api_key", "API Key"),
            ("certificate", "Certificate"),
            ("managed_identity", "Managed Identity"),
            ("service_account", "Service Account Credentials"),
            ("basic", "Basic Authentication"),
            ("none", "None"),
            ("other", "Other"),
            ("unknown", "Unknown"),
        ],
        string="Authentication Type",
        default="unknown",
        tracking=True,
        help=(
            "Authentication mechanism used by the integration. "
            "Do not store credentials, passwords, API keys, tokens, "
            "private certificates, or other secrets in this record."
        ),
    )

    # Execution Context
    production_access = fields.Boolean(
        string="Production Access",
        default=False,
        tracking=True,
        help=(
            "Indicates whether the AI Agent can access or perform actions "
            "against production systems through this integration."
        ),
    )
    human_approval_required = fields.Boolean(
        string="Human Approval Required",
        default=False,
        tracking=True,
        help=(
            "Indicates whether human approval is required before the "
            "AI Agent can perform actions through this integration."
        ),
    )
    notes = fields.Text(
        string="Notes",
        help=(
            "Additional information about the integration that is not "
            "captured by the structured fields."
        ),
    )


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
