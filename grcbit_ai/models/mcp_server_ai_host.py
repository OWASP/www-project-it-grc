# -*- coding: utf-8 -*-
from odoo import api, fields, models


class McpServer(models.Model):
    _inherit = "mcp.server"

    ai_host_connection_ids = fields.One2many("ai.host.mcp.connection", "mcp_server_id", string="AI Host Connections")
    ai_host_ids = fields.Many2many("ai.host", compute="_compute_ai_hosts", string="AI Hosts")
    ai_host_count = fields.Integer(compute="_compute_ai_hosts", string="AI Hosts")

    @api.depends("ai_host_connection_ids", "ai_host_connection_ids.ai_host_id",
                 "ai_host_connection_ids.enabled", "ai_host_connection_ids.active")
    def _compute_ai_hosts(self):
        for server in self:
            connections = server.ai_host_connection_ids.filtered(lambda item: item.active and item.enabled)
            hosts = connections.mapped("ai_host_id")
            server.ai_host_ids = [(6, 0, hosts.ids)]
            server.ai_host_count = len(hosts)
