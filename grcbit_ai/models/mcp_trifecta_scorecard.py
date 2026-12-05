# -*- coding: utf-8 -*-
from odoo import fields, models


class McpTrifectaScorecard(models.Model):
    _name = 'mcp.trifecta.scorecard'
    _description = 'MCP Trifecta Scorecard'
    _rec_name = 'tool_id'

    tool_id = fields.Many2one('mcp.server.tool', string='MCP Tool', required=True, ondelete='cascade', index=True)
    read_private_data = fields.Boolean(string='Read Private Data', default=False)
    read_private_data_description = fields.Text(string='Read Private Data Description')
    sees_untrusted_content = fields.Boolean(string='Sees Untrusted Content', default=False)
    sees_untrusted_content_description = fields.Text(string='Sees Untrusted Content Description')
    can_exfiltrate = fields.Boolean(string='Can Exfiltrate', default=False)
    can_exfiltrate_description = fields.Text(string='Can Exfiltrate Description')
