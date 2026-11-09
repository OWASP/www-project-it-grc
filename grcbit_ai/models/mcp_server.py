# -*- coding: utf-8 -*-
from odoo import fields, models


class McpServer(models.Model):
    _name = 'mcp.server'
    _description = 'MCP Server'
    _order = 'name'

    name = fields.Char(string='MCP Server Name', required=True)
    url = fields.Char(string='MCP Server URL/IP', required=True)
    description = fields.Text(string='MCP Description')
    tool_ids = fields.One2many('mcp.server.tool', 'server_id', string='Tools')
    resource_ids = fields.One2many('mcp.server.resource', 'server_id', string='Resources')
    prompt_ids = fields.One2many('mcp.server.prompt', 'server_id', string='Prompts')


class McpServerTool(models.Model):
    _name = 'mcp.server.tool'
    _description = 'MCP Server Tool'
    _order = 'name'

    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    server_id = fields.Many2one(
        'mcp.server', string='MCP Server', required=True, ondelete='cascade'
    )


class McpServerResource(models.Model):
    _name = 'mcp.server.resource'
    _description = 'MCP Server Resource'
    _order = 'name'

    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    server_id = fields.Many2one(
        'mcp.server', string='MCP Server', required=True, ondelete='cascade'
    )


class McpServerPrompt(models.Model):
    _name = 'mcp.server.prompt'
    _description = 'MCP Server Prompt'
    _order = 'name'

    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    server_id = fields.Many2one(
        'mcp.server', string='MCP Server', required=True, ondelete='cascade'
    )
