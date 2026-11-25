# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AiSystem(models.Model):
    _name = "ai.system"
    _description = "AI System"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(string="AI System", required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
        index=True, tracking=True,
    )
    owner_id = fields.Many2one("hr.employee", string="Business Owner", check_company=True, tracking=True)
    technical_owner = fields.Many2one("hr.employee", string="Technical Owner", check_company=True, tracking=True)
    purpose = fields.Text()
    it_environment_id = fields.Many2one("it.environment", string="Environment", ondelete="set null")
    status = fields.Selection(
        [("draft", "Draft"), ("active", "Active"), ("restricted", "Restricted"),
         ("retired", "Retired")],
        required=True, default="draft", tracking=True,
    )
    application_line_ids = fields.One2many(
        "ai.system.application", "system_id", string="AI Applications",
    )
    agent_line_ids = fields.One2many(
        "ai.system.agent", "system_id", string="AI Agents",
    )
    use_case_ids = fields.Many2many(
        "ai.use.case", "ai_system_use_case_rel", "system_id", "use_case_id",
        string="AI Use Cases",
    )
    it_component_ids = fields.One2many(
        "ai.system.it.component", "system_id", string="IT Components",
    )


class AiSystemItComponent(models.Model):
    _name = "ai.system.it.component"
    _description = "AI System IT Component"
    _rec_name = "it_component_id"

    system_id = fields.Many2one("ai.system", required=True, ondelete="cascade", index=True)
    it_component_id = fields.Many2one("it.components", string="IT Component", required=True, ondelete="restrict")
    ip = fields.Char(string="IP")
    url = fields.Char(string="URL")
    is_cloud = fields.Boolean(string="Cloud Hosted?", default=False)
    description = fields.Text()
    responsible = fields.Many2one("hr.employee", string="Responsible")
    tcp_inventory_ids = fields.One2many("ai.system.component.port", "component_id", string="TCP Ports")


class AiSystemComponentPort(models.Model):
    _name = "ai.system.component.port"
    _description = "AI System Component TCP Port"
    _rec_name = "tcp_ports_id"

    component_id = fields.Many2one("ai.system.it.component", required=True, ondelete="cascade", index=True)
    tcp_ports_id = fields.Many2one("tcp.ports", string="TCP Port", required=True, ondelete="restrict")
    tcp_port_description = fields.Text(related="tcp_ports_id.description", string="Description")
    business_justification = fields.Text(string="Business Justification")
    is_open = fields.Boolean(string="Internet Exposed", default=True)


class AiSystemApplication(models.Model):
    _name = "ai.system.application"
    _description = "AI System Application"
    _order = "system_id, application_id"

    system_id = fields.Many2one("ai.system", required=True, ondelete="cascade", index=True)
    application_id = fields.Many2one("ai.application", required=True, ondelete="restrict", index=True)
    description = fields.Text()

    _system_application_unique = models.Constraint(
        "UNIQUE(system_id, application_id)",
        "An AI application can only be linked once to the same AI System.",
    )


class AiSystemAgent(models.Model):
    _name = "ai.system.agent"
    _description = "AI System Agent"
    _order = "system_id, ai_agent_id"

    system_id = fields.Many2one("ai.system", required=True, ondelete="cascade", index=True)
    ai_agent_id = fields.Many2one("ai.agent", required=True, ondelete="restrict", index=True)
    function = fields.Text()

    _system_agent_unique = models.Constraint(
        "UNIQUE(system_id, ai_agent_id)",
        "An AI agent can only be linked once to the same AI System.",
    )


class AiApplication(models.Model):
    _name = "ai.application"
    _description = "AI Application"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    name = fields.Char(
        string="AI Application", required=True, index=True, tracking=True,
        help="Name used to identify the AI-enabled application. Examples: Procurement Copilot, "
             "Customer Support Chatbot, Contract Review Portal, or Coding Assistant.",
    )
    description = fields.Text(
        string="Description",
        help="High-level description of the application, its intended function, and the "
             "AI-enabled capabilities presented to users.",
    )
    status = fields.Selection(
        [("planned", "Planned"), ("development", "In Development"), ("testing", "Testing"),
         ("pilot", "Pilot"), ("production", "Production"), ("suspended", "Suspended"),
         ("retired", "Retired")],
        string="Status", required=True, default="planned", tracking=True,
        help="Current lifecycle status of the AI application.",
    )
    application_type = fields.Selection(
        [("chatbot", "Chatbot"), ("copilot", "Copilot"), ("web_application", "Web Application"),
         ("mobile_application", "Mobile Application"), ("desktop_application", "Desktop Application"),
         ("ide_extension", "IDE Extension"), ("browser_extension", "Browser Extension"),
         ("embedded_assistant", "Embedded Assistant"), ("messaging_bot", "Messaging Bot"),
         ("voice_assistant", "Voice Assistant"), ("api_service", "API or Backend Service"),
         ("other", "Other")],
        string="Application Type", required=True, default="web_application", tracking=True,
        help="Type of application or interface through which users or systems consume the AI-enabled capability.",
    )
    application_type_description = fields.Char(
        string="Other Application Type", help="Description of the application type when 'Other' is selected.",
    )
    interaction_mode = fields.Selection(
        [("conversational", "Conversational"), ("form_based", "Form-Based"),
         ("embedded_suggestions", "Embedded Suggestions"), ("document_processing", "Document Processing"),
         ("voice", "Voice"), ("background_processing", "Background Processing"), ("api", "API"),
         ("mixed", "Mixed"), ("other", "Other")],
        string="Interaction Mode", required=True, default="conversational", tracking=True,
        help="Primary method through which users or systems interact with the AI application.",
    )
    user_scope = fields.Selection(
        [("single_user", "Single User"), ("internal_team", "Internal Team"),
         ("organization", "Entire Organization"), ("customers", "Customers"), ("partners", "Partners"),
         ("public", "Public Users"), ("mixed", "Mixed Users"), ("system_to_system", "System-to-System"),
         ("unknown", "Unknown")],
        string="User Scope", required=True, default="internal_team", tracking=True,
        help="Primary population authorized or expected to use the AI application.",
    )
    estimated_user_count = fields.Integer(
        string="Estimated Users", default=0,
        help="Approximate number of expected application users. Use zero when the number has not been determined.",
    )
    access_channel = fields.Selection(
        [("browser", "Web Browser"), ("mobile", "Mobile Device"), ("desktop", "Desktop Client"),
         ("ide", "Integrated Development Environment"), ("messaging", "Messaging Platform"),
         ("voice", "Voice Interface"), ("api", "API"), ("multiple", "Multiple Channels"), ("other", "Other")],
        string="Access Channel", required=True, default="browser", tracking=True,
        help="Primary channel through which users or systems access the AI application.",
    )
    base_url = fields.Char(
        string="Application URL",
        help="Non-secret URL used to access the application. Do not include session identifiers, "
             "authentication tokens, API keys, passwords, or other credentials.",
    )
    public_access = fields.Boolean(
        string="Publicly Accessible", default=False, tracking=True,
        help="Indicates whether the application can be reached from the public Internet. "
             "This does not necessarily mean that anonymous access is permitted.",
    )
    anonymous_access = fields.Boolean(
        string="Anonymous Access", default=False, tracking=True,
        help="Indicates whether users can interact with the AI application without authenticating.",
    )
    authentication_type = fields.Selection(
        [("corporate_sso", "Corporate SSO"), ("oauth_oidc", "OAuth / OpenID Connect"),
         ("saml", "SAML"), ("local_account", "Local Account"), ("api_credential", "API Credential"),
         ("certificate", "Certificate"), ("anonymous", "Anonymous"), ("mixed", "Mixed"),
         ("external_managed", "Managed by External Platform"), ("unknown", "Unknown")],
        string="Authentication Type", required=True, default="unknown", tracking=True,
        help="Primary authentication mechanism used to access the AI application. Do not store "
             "credentials, passwords, tokens, certificates, or secrets in this record.",
    )
    sso_enabled = fields.Boolean(
        string="SSO Enabled", default=False, tracking=True,
        help="Indicates whether centralized single sign-on is enabled for the AI application.",
    )
    mfa_enabled = fields.Boolean(
        string="MFA Enabled", default=False, tracking=True,
        help="Indicates whether multi-factor authentication is enforced for application access.",
    )
    role_based_access_enabled = fields.Boolean(
        string="Role-Based Access", default=False, tracking=True,
        help="Indicates whether application functions are restricted according to assigned user roles.",
    )
    user_authorization_enforced = fields.Boolean(
        string="User Authorization Enforced", default=True, tracking=True,
        help="Indicates whether the application respects the effective permissions of the authenticated "
             "user when displaying information or allowing actions.",
    )
    ai_disclosure_enabled = fields.Boolean(
        string="AI Disclosure", default=True, tracking=True,
        help="Indicates whether users are clearly informed that they are interacting with an "
             "AI-enabled application or receiving AI-generated content.",
    )
    output_review_supported = fields.Boolean(
        string="Output Review Supported", default=True, tracking=True,
        help="Indicates whether users can review AI-generated output before it is accepted, submitted, published, or used.",
    )
    user_feedback_enabled = fields.Boolean(
        string="User Feedback Enabled", default=False, tracking=True,
        help="Indicates whether users can report inaccurate, inappropriate, unsafe, or otherwise problematic AI-generated results.",
    )
    appeal_or_correction_enabled = fields.Boolean(
        string="Correction or Appeal Available", default=False, tracking=True,
        help="Indicates whether users can request correction or challenge an AI-generated result or recommendation.",
    )
    source_citations_displayed = fields.Boolean(
        string="Source Citations Displayed", default=False, tracking=True,
        help="Indicates whether the application shows the sources or references used to produce an AI-generated response.",
    )
    confidence_displayed = fields.Boolean(
        string="Confidence Displayed", default=False, tracking=True,
        help="Indicates whether the application communicates uncertainty, confidence, or limitations associated with AI output.",
    )
    file_upload_enabled = fields.Boolean(
        string="File Upload Enabled", default=False, tracking=True,
        help="Indicates whether users can upload files for processing by the AI application.",
    )
    supported_file_types = fields.Char(
        string="Supported File Types",
        help="Comma-separated list of file extensions accepted by the application. Example: PDF, DOCX, XLSX, PNG.",
    )
    voice_input_enabled = fields.Boolean(
        string="Voice Input Enabled", default=False, tracking=True,
        help="Indicates whether the application accepts spoken input.",
    )
    image_input_enabled = fields.Boolean(
        string="Image Input Enabled", default=False, tracking=True,
        help="Indicates whether the application accepts images as input.",
    )
    generated_content_download_enabled = fields.Boolean(
        string="Generated Content Download", default=False, tracking=True,
        help="Indicates whether users can download AI-generated files, reports, code, images, or other content.",
    )
    conversation_history_enabled = fields.Boolean(
        string="Conversation History Enabled", default=False, tracking=True,
        help="Indicates whether the application stores previous conversations or interactions.",
    )
    conversation_retention_days = fields.Integer(
        string="Conversation Retention Days", default=0,
        help="Number of days that conversation or interaction history is retained. Use zero when history "
             "is not retained or when the retention period has not been defined.",
    )
    user_can_delete_history = fields.Boolean(
        string="User Can Delete History", default=False, tracking=True,
        help="Indicates whether users can delete their stored conversation or interaction history.",
    )
    input_validation_enabled = fields.Boolean(
        string="Input Validation", default=False, tracking=True,
        help="Indicates whether user input is validated before it is sent for AI processing.",
    )
    input_filtering_enabled = fields.Boolean(
        string="Input Filtering", default=False, tracking=True,
        help="Indicates whether the application filters prohibited, unsafe, sensitive, or unsupported user input.",
    )
    output_filtering_enabled = fields.Boolean(
        string="Output Filtering", default=False, tracking=True,
        help="Indicates whether AI-generated output is filtered before it is presented or returned to the user.",
    )
    rate_limiting_enabled = fields.Boolean(
        string="Rate Limiting", default=False, tracking=True,
        help="Indicates whether the application limits the frequency or volume of user requests.",
    )
    session_timeout_enabled = fields.Boolean(
        string="Session Timeout", default=False, tracking=True,
        help="Indicates whether inactive application sessions are automatically terminated.",
    )
    audit_logging_enabled = fields.Boolean(
        string="Audit Logging", default=False, tracking=True,
        help="Indicates whether relevant user interactions, administrative changes, and AI application events are recorded.",
    )
    notes = fields.Text(
        string="Notes", help="Additional information about the AI application that is not represented by the structured fields.",
    )

    @api.constrains("estimated_user_count")
    def _check_estimated_user_count(self):
        for application in self:
            if application.estimated_user_count < 0:
                raise ValidationError(_("Estimated Users cannot be negative."))

    @api.constrains("conversation_retention_days")
    def _check_conversation_retention_days(self):
        for application in self:
            if application.conversation_retention_days < 0:
                raise ValidationError(_("Conversation Retention Days cannot be negative."))

    @api.constrains("application_type", "application_type_description")
    def _check_other_application_type(self):
        for application in self:
            if application.application_type == "other" and not application.application_type_description:
                raise ValidationError(_("Describe the application type when 'Other' is selected."))

    @api.constrains("authentication_type", "anonymous_access", "public_access")
    def _check_anonymous_access(self):
        for application in self:
            if application.authentication_type == "anonymous" and not application.anonymous_access:
                raise ValidationError(_("Anonymous authentication requires Anonymous Access to be enabled."))
            if application.anonymous_access and not application.public_access:
                raise ValidationError(_("An application that permits anonymous access must be publicly accessible."))

    @api.constrains("file_upload_enabled", "supported_file_types")
    def _check_supported_file_types(self):
        for application in self:
            if application.supported_file_types and not application.file_upload_enabled:
                raise ValidationError(_("Supported File Types can only be configured when File Upload is enabled."))

    @api.constrains("conversation_history_enabled", "conversation_retention_days", "user_can_delete_history")
    def _check_conversation_history(self):
        for application in self:
            if not application.conversation_history_enabled and (
                application.conversation_retention_days > 0 or application.user_can_delete_history
            ):
                raise ValidationError(_("Conversation retention and deletion options require Conversation History to be enabled."))


class AiAgent(models.Model):
    _name = "ai.agent"
    _description = "AI Agent"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(
        string="AI Agent",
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
    integration_ids = fields.One2many("ai.integration", "agent_id", string="Integrations")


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
    _description = "AI Integration"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    # Identification
    name = fields.Char(
        string="AI Integration",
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
    agent_id = fields.Many2one("ai.agent", string="AI Agent", ondelete="set null")
    application_id = fields.Many2one("ai.application", string="AI Application", ondelete="set null")
    _source_exclusive = models.Constraint(
        "CHECK (agent_id IS NULL OR application_id IS NULL)",
        "An integration can be associated with an AI agent or an AI application, but not both.",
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
    target_it_inventory_id = fields.Many2many(
        "it.inventory", compute="_compute_target_it_inventory_id",
        inverse="_inverse_target_it_inventory_id", string="IT Systems",
    )
    it_system_line_ids = fields.One2many("ai.integration.it.system", "integration_id", string="IT Systems")
    knowledge_source_line_ids = fields.One2many(
        "ai.integration.knowledge.source", "integration_id", string="AI Knowledge Sources",
    )
    data_source_line_ids = fields.One2many(
        "ai.integration.data.source", "integration_id", string="AI Data Sources",
    )

    @api.depends("it_system_line_ids.it_inventory_id")
    def _compute_target_it_inventory_id(self):
        for integration in self:
            integration.target_it_inventory_id = integration.it_system_line_ids.mapped("it_inventory_id")

    def _inverse_target_it_inventory_id(self):
        for integration in self:
            selected = integration.target_it_inventory_id
            lines = integration.it_system_line_ids
            retained = lines.filtered(lambda line: line.it_inventory_id in selected)
            missing = selected - retained.mapped("it_inventory_id")
            (lines - retained).unlink()
            self.env["ai.integration.it.system"].create([
                {"integration_id": integration.id, "it_inventory_id": system.id} for system in missing
            ])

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


class AiKnowledgeSource(models.Model):
    _name = "ai.knowledge.source"
    _description = "AI Knowledge Source"
    _order = "name"

    name = fields.Char(string="AI Knowledge Source", required=True, index=True)
    description = fields.Text()


class AiDataSource(models.Model):
    _name = "ai.data.source"
    _description = "AI Data Source"
    _order = "name"

    name = fields.Char(string="AI Data Source", required=True, index=True)
    description = fields.Text()


class AiIntegrationItSystem(models.Model):
    _name = "ai.integration.it.system"
    _description = "AI Integration IT System"
    _rec_name = "it_inventory_id"

    integration_id = fields.Many2one("ai.integration", required=True, ondelete="cascade", index=True)
    it_inventory_id = fields.Many2one("it.inventory", string="IT System", required=True, ondelete="restrict")
    description = fields.Text()
    _unique_link = models.Constraint("UNIQUE(integration_id, it_inventory_id)", "This IT system is already linked to the integration.")

    def action_view_details(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id,
                "views": [(False, "form")], "target": "new"}


class AiIntegrationKnowledgeSource(models.Model):
    _name = "ai.integration.knowledge.source"
    _description = "AI Integration Knowledge Source"
    _rec_name = "knowledge_source_id"

    integration_id = fields.Many2one("ai.integration", required=True, ondelete="cascade", index=True)
    knowledge_source_id = fields.Many2one("ai.knowledge.source", string="AI Knowledge Source", required=True, ondelete="restrict")
    description = fields.Text()
    _unique_link = models.Constraint("UNIQUE(integration_id, knowledge_source_id)", "This knowledge source is already linked to the integration.")

    def action_view_details(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id,
                "views": [(False, "form")], "target": "new"}


class AiIntegrationDataSource(models.Model):
    _name = "ai.integration.data.source"
    _description = "AI Integration Data Source"
    _rec_name = "data_source_id"

    integration_id = fields.Many2one("ai.integration", required=True, ondelete="cascade", index=True)
    data_source_id = fields.Many2one("ai.data.source", string="AI Data Source", required=True, ondelete="restrict")
    description = fields.Text()
    _unique_link = models.Constraint("UNIQUE(integration_id, data_source_id)", "This data source is already linked to the integration.")

    def action_view_details(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id,
                "views": [(False, "form")], "target": "new"}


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
