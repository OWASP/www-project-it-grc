# -*- coding: utf-8 -*-
from odoo import fields, models


class McpServer(models.Model):
    _name = 'mcp.server'
    _description = 'MCP Server'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='MCP Server Name', required=True)
    server_type = fields.Selection(
        [('remote', 'Remote'), ('local', 'Local')],
        string='Type',
        default='remote',
        required=True,
    )
    url = fields.Char(string='MCP Server URL/IP', required=True)
    description = fields.Text(string='MCP Description')
    active = fields.Boolean(default=True)
    tool_ids = fields.One2many('mcp.server.tool', 'server_id', string='Tools')
    resource_ids = fields.One2many('mcp.server.resource', 'server_id', string='Resources')
    prompt_ids = fields.One2many('mcp.server.prompt', 'server_id', string='Prompts')


class McpServerTool(models.Model):
    _name = 'mcp.server.tool'
    _description = 'MCP Server Tool'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Name',
        required=True,
        help='Executable functions that AI applications can invoke to perform actions (e.g., file operations, API calls, database queries)',
    )
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    server_id = fields.Many2one(
        'mcp.server', string='MCP Server', required=True, ondelete='cascade'
    )


class McpServerResource(models.Model):
    _name = 'mcp.server.resource'
    _description = 'MCP Server Resource'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Name',
        required=True,
        help='Data sources that provide contextual information to AI applications (e.g., file contents, database records, API responses)',
    )
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    server_id = fields.Many2one(
        'mcp.server', string='MCP Server', required=True, ondelete='cascade'
    )


class McpServerPrompt(models.Model):
    _name = 'mcp.server.prompt'
    _description = 'MCP Server Prompt'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Name',
        required=True,
        help='Reusable templates that help structure interactions with language models (e.g., system prompts, few-shot examples)',
    )
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    server_id = fields.Many2one(
        'mcp.server', string='MCP Server', required=True, ondelete='cascade'
    )
