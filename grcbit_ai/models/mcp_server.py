# -*- coding: utf-8 -*-
from odoo import fields, models


class McpServer(models.Model):
    _name = 'mcp.server'
    _description = 'MCP Server'
    _order = 'name'

    name = fields.Char(string='MCP Server Name', required=True)
    url = fields.Char(string='MCP Server URL/IP', required=True)
    description = fields.Text(string='MCP Description')
