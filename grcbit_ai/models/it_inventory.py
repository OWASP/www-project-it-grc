from odoo import api, fields, models


class ItInventory(models.Model):
    _inherit = "it.inventory"

    mcp_server_ids = fields.Many2many(
        "mcp.server", "it_inventory_mcp_server_rel", "it_inventory_id", "mcp_server_id",
        string="MCP Servers", groups="grcbit_ai.group_ai",
    )
    ai_host_ids = fields.Many2many(
        "ai.host", "it_inventory_ai_host_rel", "it_inventory_id", "ai_host_id",
        string="AI Hosts", groups="grcbit_ai.group_ai",
    )
    ai_system_ids = fields.Many2many(
        "ai.system", "ai_system_it_inventory_rel", "it_inventory_id", "ai_system_id",
        string="AI Systems", groups="grcbit_ai.group_ai",
    )
    mcp_tool_ids = fields.Many2many(
        "mcp.server.tool", "mcp_tool_it_inventory_rel", "it_inventory_id", "tool_id",
        string="MCP Tools", groups="grcbit_ai.group_ai",
    )
    ai_application_ids = fields.Many2many(
        "ai.application", compute="_compute_ai_architecture_records",
        string="AI Applications", groups="grcbit_ai.group_ai",
    )
    ai_agent_ids = fields.Many2many(
        "ai.agent", compute="_compute_ai_architecture_records",
        string="AI Agents", groups="grcbit_ai.group_ai",
    )
    ai_llm_model_ids = fields.Many2many(
        "llm.model", compute="_compute_ai_architecture_records",
        string="LLM Models", groups="grcbit_ai.group_ai",
    )
    ai_mcp_tool_ids = fields.Many2many(
        "mcp.server.tool", compute="_compute_ai_architecture_records",
        string="MCP Tools", groups="grcbit_ai.group_ai",
    )
    ai_integration_ids = fields.Many2many(
        "ai.integration", compute="_compute_ai_architecture_records",
        string="AI Integrations", groups="grcbit_ai.group_ai",
    )
    ai_knowledge_source_ids = fields.Many2many(
        "ai.knowledge.source", compute="_compute_ai_architecture_records",
        string="Knowledge Sources", groups="grcbit_ai.group_ai",
    )

    @api.depends(
        "ai_system_ids", "ai_system_ids.application_ids", "ai_system_ids.agent_ids",
        "ai_system_ids.integration_ids", "ai_system_ids.knowledge_source_ids",
        "ai_system_ids.application_ids.llm_model_ids", "ai_system_ids.agent_ids.llm_model_ids",
        "ai_system_ids.mcp_connection_ids.active",
        "ai_system_ids.mcp_connection_ids.host_connection_id.active",
        "ai_system_ids.mcp_connection_ids.host_connection_id.enabled",
        "ai_system_ids.mcp_connection_ids.host_connection_id.mcp_server_id",
        "mcp_server_ids", "mcp_server_ids.tool_ids", "mcp_tool_ids",
    )
    def _compute_ai_architecture_records(self):
        for inventory in self:
            systems = inventory.ai_system_ids
            applications = systems.mapped("application_ids")
            agents = systems.mapped("agent_ids")
            servers = systems.mapped("mcp_server_ids") | inventory.mcp_server_ids
            tools = inventory.mcp_tool_ids | self.env["mcp.server.tool"].search([
                ("server_id", "in", servers.ids),
            ])
            inventory.ai_application_ids = applications
            inventory.ai_agent_ids = agents
            inventory.ai_llm_model_ids = (
                applications.mapped("llm_model_ids") | agents.mapped("llm_model_ids")
            )
            inventory.ai_mcp_tool_ids = tools
            inventory.ai_integration_ids = systems.mapped("integration_ids")
            inventory.ai_knowledge_source_ids = systems.mapped("knowledge_source_ids")
