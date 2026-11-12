from odoo import fields, models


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
