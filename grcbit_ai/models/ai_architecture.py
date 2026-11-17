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
    status = fields.Selection(
        [("draft", "Draft"), ("active", "Active"), ("restricted", "Restricted"),
         ("retired", "Retired")],
        required=True, default="draft", tracking=True,
    )
    criticality = fields.Selection(
        [("low", "Low"), ("medium", "Medium"), ("high", "High"), ("critical", "Critical")],
        required=True, default="medium", tracking=True,
    )
    application_ids = fields.One2many("ai.application", "ai_system_id")
    agent_ids = fields.One2many("ai.agent", "ai_system_id")
    host_ids = fields.One2many("ai.host", "ai_system_id")
    integration_ids = fields.One2many("ai.integration", "ai_system_id")
    it_component_ids = fields.One2many("ai.system.it.component", "ai_system_id", string="IT Components")
    mcp_connection_ids = fields.One2many("ai.agent.mcp.connection", "ai_system_id")
    knowledge_source_ids = fields.Many2many(
        "ai.knowledge.source", compute="_compute_connected_assets", string="Knowledge Sources",
    )
    mcp_server_ids = fields.Many2many(
        "mcp.server", compute="_compute_connected_assets", string="MCP Servers",
    )

    @api.depends(
        "application_ids.knowledge_source_ids", "agent_ids.knowledge_source_ids",
        "mcp_connection_ids.active", "mcp_connection_ids.host_connection_id.active",
        "mcp_connection_ids.host_connection_id.enabled",
        "mcp_connection_ids.host_connection_id.mcp_server_id",
    )
    def _compute_connected_assets(self):
        for system in self:
            assignments = system.mcp_connection_ids.filtered(
                lambda assignment: assignment.active
                and assignment.host_connection_id.active
                and assignment.host_connection_id.enabled
            )
            system.knowledge_source_ids = (
                system.application_ids.mapped("knowledge_source_ids")
                | system.agent_ids.mapped("knowledge_source_ids")
            )
            system.mcp_server_ids = assignments.mapped("host_connection_id.mcp_server_id")

    def _action_open_related(self, model_name, domain, title):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": title,
            "res_model": model_name,
            "view_mode": "list,form",
            "domain": domain,
        }

    def action_open_applications(self):
        self.ensure_one()
        return self._action_open_related("ai.application", [("ai_system_id", "=", self.id)], _("Applications"))

    def action_open_agents(self):
        self.ensure_one()
        return self._action_open_related("ai.agent", [("ai_system_id", "=", self.id)], _("AI Agents"))

    def action_open_hosts(self):
        self.ensure_one()
        return self._action_open_related("ai.host", [("ai_system_id", "=", self.id)], _("AI Hosts"))

    def action_open_mcp_servers(self):
        self.ensure_one()
        return self._action_open_related("mcp.server", [("id", "in", self.mcp_server_ids.ids)], _("MCP Servers"))

    def action_open_mcp_tools(self):
        self.ensure_one()
        return self._action_open_related(
            "mcp.server.tool", [("server_id", "in", self.mcp_server_ids.ids)], _("MCP Tools"),
        )

    def action_open_integrations(self):
        self.ensure_one()
        return self._action_open_related(
            "ai.integration", [("ai_system_id", "=", self.id)], _("Integrations"),
        )


class AiSystemItComponent(models.Model):
    _name = "ai.system.it.component"
    _description = "AI System IT Component"
    _rec_name = "it_component_id"

    ai_system_id = fields.Many2one("ai.system", string="AI System", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="ai_system_id.company_id", store=True, readonly=True, index=True)
    it_component_id = fields.Many2one("it.components", string="IT Component", required=True, ondelete="restrict")
    ip = fields.Char(string="IP")
    url = fields.Char(string="URL")
    is_cloud = fields.Boolean(string="Cloud Hosted?", default=False)
    description = fields.Text()
    responsible = fields.Many2one("hr.employee", string="Responsible")
    tcp_port_ids = fields.One2many("ai.system.tcp.port", "component_id", string="TCP Ports")


class AiSystemTcpPort(models.Model):
    _name = "ai.system.tcp.port"
    _description = "AI System TCP Port"
    _rec_name = "tcp_ports_id"

    component_id = fields.Many2one("ai.system.it.component", required=True, ondelete="cascade", index=True)
    tcp_ports_id = fields.Many2one("tcp.ports", string="TCP Port", required=True, ondelete="restrict")
    tcp_port_description = fields.Text(related="tcp_ports_id.description", string="Description")
    business_justification = fields.Text()
    is_open = fields.Boolean(string="Internet Exposed", default=True)


class AiApplication(models.Model):
    _name = "ai.application"
    _description = "AI Application"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    ai_system_id = fields.Many2one(
        "ai.system", required=True, ondelete="cascade", check_company=True, index=True,
        tracking=True,
    )
    company_id = fields.Many2one(
        related="ai_system_id.company_id", store=True, readonly=True, index=True,
    )
    owner_id = fields.Many2one("hr.employee", check_company=True, tracking=True)
    ai_host_id = fields.Many2one("ai.host", ondelete="set null", check_company=True, tracking=True)
    status = fields.Selection(
        [("development", "Development"), ("production", "Production"),
         ("suspended", "Suspended"), ("retired", "Retired")],
        required=True, default="development", tracking=True,
    )
    purpose = fields.Text()
    business_process_ids = fields.Many2many(
        "business.process", "ai_application_business_process_rel", "application_id",
        "business_process_id", string="Business Processes",
    )
    llm_model_ids = fields.Many2many(
        "llm.model", "ai_application_llm_model_rel", "application_id", "llm_model_id",
        string="LLM Models",
    )
    agent_ids = fields.Many2many(
        "ai.agent", "ai_application_agent_rel", "application_id", "agent_id",
        string="AI Agents",
    )
    integration_ids = fields.One2many("ai.integration", "ai_application_id")
    knowledge_source_ids = fields.Many2many(
        "ai.knowledge.source", "ai_application_knowledge_source_rel",
        "application_id", "knowledge_source_id", string="Knowledge Sources",
    )

    @api.constrains("ai_system_id", "ai_host_id")
    def _check_host_system(self):
        for record in self:
            if record.ai_host_id and record.ai_host_id.ai_system_id != record.ai_system_id:
                raise ValidationError(_("The selected AI Host belongs to a different AI System."))


class AiAgent(models.Model):
    _name = "ai.agent"
    _description = "AI Agent"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    ai_system_id = fields.Many2one(
        "ai.system", required=True, ondelete="cascade", check_company=True,
        index=True, tracking=True,
    )
    company_id = fields.Many2one(
        related="ai_system_id.company_id", store=True, readonly=True, index=True,
    )
    owner_id = fields.Many2one("hr.employee", check_company=True, tracking=True)
    ai_host_id = fields.Many2one("ai.host", ondelete="set null", check_company=True, tracking=True)
    application_ids = fields.Many2many(
        "ai.application", "ai_application_agent_rel", "agent_id", "application_id",
        string="Applications",
    )
    llm_model_ids = fields.Many2many(
        "llm.model", "ai_agent_llm_model_rel", "agent_id", "llm_model_id",
        string="LLM Models",
    )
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
    mcp_connection_ids = fields.One2many("ai.agent.mcp.connection", "agent_id")
    integration_ids = fields.One2many("ai.integration", "ai_agent_id")
    knowledge_source_ids = fields.Many2many(
        "ai.knowledge.source", "ai_agent_knowledge_source_rel",
        "agent_id", "knowledge_source_id", string="Knowledge Sources",
    )

    @api.constrains("ai_system_id", "ai_host_id")
    def _check_host_system(self):
        for record in self:
            if record.ai_host_id and record.ai_host_id.ai_system_id != record.ai_system_id:
                raise ValidationError(_("The selected AI Host belongs to a different AI System."))

    @api.constrains("ai_system_id", "application_ids")
    def _check_application_system(self):
        for record in self:
            if any(application.ai_system_id != record.ai_system_id for application in record.application_ids):
                raise ValidationError(_("An AI Agent can only be linked to Applications in its AI System."))


class AiAgentMcpConnection(models.Model):
    _name = "ai.agent.mcp.connection"
    _description = "AI Agent MCP Assignment"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "agent_id, id"
    _check_company_auto = True

    name = fields.Char(compute="_compute_name", store=True)
    active = fields.Boolean(default=True, tracking=True)
    agent_id = fields.Many2one(
        "ai.agent", required=True, ondelete="cascade", check_company=True, index=True,
    )
    ai_system_id = fields.Many2one(
        related="agent_id.ai_system_id", store=True, readonly=True, index=True,
    )
    company_id = fields.Many2one(
        related="agent_id.company_id", store=True, readonly=True, index=True,
    )
    host_connection_id = fields.Many2one(
        "ai.host.mcp.connection", required=True, ondelete="restrict",
        check_company=True, index=True,
    )
    mcp_server_id = fields.Many2one(related="host_connection_id.mcp_server_id", store=True, readonly=True)
    allowed_tool_ids = fields.Many2many(
        "mcp.server.tool", "ai_agent_mcp_tool_rel", "assignment_id", "tool_id",
        string="Allowed Tools",
        help="An explicit allowlist; an empty list grants no tools to this Agent.",
    )
    notes = fields.Text()

    @api.depends("agent_id.name", "host_connection_id.name")
    def _compute_name(self):
        for record in self:
            record.name = _("%(agent)s → %(connection)s") % {
                "agent": record.agent_id.name or _("New Agent"),
                "connection": record.host_connection_id.name or _("New MCP Connection"),
            }

    @api.constrains("agent_id", "host_connection_id", "allowed_tool_ids")
    def _check_connection_scope(self):
        for record in self:
            if record.agent_id.ai_host_id and record.host_connection_id.ai_host_id != record.agent_id.ai_host_id:
                raise ValidationError(_("The MCP connection must belong to the Agent's AI Host."))
            if (
                record.host_connection_id.ai_host_id.ai_system_id
                and record.host_connection_id.ai_host_id.ai_system_id != record.agent_id.ai_system_id
            ):
                raise ValidationError(_("The MCP connection Host belongs to a different AI System."))
            if any(tool.server_id != record.host_connection_id.mcp_server_id for tool in record.allowed_tool_ids):
                raise ValidationError(_("Allowed tools must belong to the MCP Server selected by this connection."))

    @api.constrains("active", "agent_id", "host_connection_id")
    def _check_active_duplicate(self):
        for record in self.filtered("active"):
            duplicate = self.search_count([
                ("id", "!=", record.id), ("active", "=", True),
                ("agent_id", "=", record.agent_id.id),
                ("host_connection_id", "=", record.host_connection_id.id),
            ])
            if duplicate:
                raise ValidationError(_("An active MCP assignment for this Agent and connection already exists."))


class AiIntegration(models.Model):
    _name = "ai.integration"
    _description = "AI Integration"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(required=True, index=True, tracking=True)
    description = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    ai_system_id = fields.Many2one(
        "ai.system", required=True, ondelete="cascade", check_company=True, index=True,
    )
    company_id = fields.Many2one(
        related="ai_system_id.company_id", store=True, readonly=True, index=True,
    )
    ai_application_id = fields.Many2one(
        "ai.application", ondelete="cascade", check_company=True, index=True,
    )
    ai_agent_id = fields.Many2one("ai.agent", ondelete="cascade", check_company=True, index=True)
    integration_type = fields.Selection(
        [("api", "API"), ("database", "Database"), ("file", "File System"),
         ("identity", "Identity Provider"), ("messaging", "Messaging"),
         ("mcp", "MCP"), ("other", "Other")],
        required=True, default="api", tracking=True,
    )
    third_party_id = fields.Many2one("third.party", ondelete="set null", tracking=True)
    target_it_inventory_id = fields.Many2one(
        "it.inventory", ondelete="restrict", index=True, tracking=True,
    )
    business_process_ids = fields.Many2many(
        "business.process", "ai_integration_business_process_rel", "integration_id",
        "business_process_id", string="Business Processes",
    )
    data_classification_id = fields.Many2one("data.classification", ondelete="set null", tracking=True)
    authentication_method = fields.Selection(
        [("none", "None"), ("oauth", "OAuth"), ("api_key", "API Key"),
         ("service_account", "Service Account"), ("other", "Other"), ("unknown", "Unknown")],
        required=True, default="unknown", tracking=True,
    )
    human_approval_required = fields.Boolean(default=True, tracking=True)
    notes = fields.Text()

    @api.constrains("ai_system_id", "ai_application_id", "ai_agent_id")
    def _check_related_system(self):
        for record in self:
            if not record.ai_application_id and not record.ai_agent_id:
                raise ValidationError(_("An Integration must be linked to an Application or an Agent."))
            if record.ai_application_id and record.ai_application_id.ai_system_id != record.ai_system_id:
                raise ValidationError(_("The Application must belong to the selected AI System."))
            if record.ai_agent_id and record.ai_agent_id.ai_system_id != record.ai_system_id:
                raise ValidationError(_("The Agent must belong to the selected AI System."))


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
    application_ids = fields.Many2many(
        "ai.application", "ai_application_knowledge_source_rel",
        "knowledge_source_id", "application_id", string="Applications", check_company=True,
    )
    agent_ids = fields.Many2many(
        "ai.agent", "ai_agent_knowledge_source_rel",
        "knowledge_source_id", "agent_id", string="AI Agents", check_company=True,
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
    source_it_inventory_id = fields.Many2one(
        "it.inventory", ondelete="restrict", index=True,
    )
    third_party_id = fields.Many2one("third.party", ondelete="set null")
    embedding_model_id = fields.Many2one("llm.model", ondelete="restrict")
    vector_store_used = fields.Boolean(default=False, tracking=True)
    retention_policy = fields.Text()
    data_classification_id = fields.Many2one("data.classification", ondelete="set null", tracking=True)
    notes = fields.Text()


class LlmModelArchitecture(models.Model):
    _inherit = "llm.model"

    provider = fields.Char(index=True, tracking=True)
    version = fields.Char()
    hosting_type = fields.Selection(
        [("provider_hosted", "Provider Hosted"), ("private_cloud", "Private Cloud"),
         ("on_premise", "On-Premises"), ("open_source", "Open Source"), ("other", "Other")],
        tracking=True,
    )
    approved_for_use = fields.Boolean(default=False, tracking=True)
    contract_reference = fields.Char()
    data_used_for_training = fields.Boolean(default=False, tracking=True)
    data_retention_notes = fields.Text()


class AiHostArchitecture(models.Model):
    _inherit = "ai.host"

    ai_system_id = fields.Many2one("ai.system", ondelete="set null", check_company=True, index=True, tracking=True)
    third_party_id = fields.Many2one("third.party", ondelete="set null", tracking=True)
    it_environment_id = fields.Many2one("it.environment", ondelete="set null", tracking=True)

    @api.constrains("ai_system_id", "company_id")
    def _check_ai_system_company(self):
        for record in self:
            if record.ai_system_id and record.ai_system_id.company_id != record.company_id:
                raise ValidationError(_("The AI Host and AI System must belong to the same company."))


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
