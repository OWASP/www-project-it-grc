# -*- coding: utf-8 -*-
from odoo import fields, models


class McpTrifectaScorecard(models.Model):
    _name = 'mcp.trifecta.scorecard'
    _description = 'MCP Trifecta Scorecard'
    _rec_name = 'tool_id'

    _tool_unique = models.Constraint(
        'UNIQUE (tool_id)', 'Each MCP tool can have only one Trifecta Scorecard.',
    )

    tool_id = fields.Many2one('mcp.server.tool', string='MCP Tool', required=True, ondelete='cascade', index=True)
    read_private_data = fields.Boolean(
        string='Read Private Data', default=False,
        help='The agent can read sensitive information such as emails, files, messages, or databases.',
    )
    read_private_data_description = fields.Text(string='Read Private Data Description')
    sees_untrusted_content = fields.Boolean(
        string='Sees Untrusted Content', default=False,
        help='The agent processes external text or data written by strangers, such as incoming emails, '
             'web pages, shared documents, or public GitHub issues.',
    )
    sees_untrusted_content_description = fields.Text(string='Sees Untrusted Content Description')
    can_exfiltrate = fields.Boolean(
        string='Can Exfiltrate', default=False,
        help='The agent can send information outside its system, such as by sending emails, '
             'making web requests, or posting public issues.',
    )
    can_exfiltrate_description = fields.Text(string='Can Exfiltrate Description')
