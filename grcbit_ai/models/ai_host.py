# -*- coding: utf-8 -*-
from odoo import fields, models


class AiHost(models.Model):
    _name = 'ai.host'
    _description = 'AI Host'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    llm_model_ids = fields.One2many('llm.model', 'ai_host_id', string='LLM Models')
    mcp_client_capability_ids = fields.One2many(
        'mcp.client.capability', 'ai_host_id', string='MCP Client Capabilities'
    )
    ai_app_ids = fields.One2many('ai.app', 'ai_host_id', string='AI Applications')


class LlmModel(models.Model):
    _name = 'llm.model'
    _description = 'LLM Model'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    ai_host_id = fields.Many2one(
        'ai.host', string='AI Host', required=True, ondelete='cascade'
    )


class McpClientCapability(models.Model):
    _name = 'mcp.client.capability'
    _description = 'MCP Client Capability'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    ai_host_id = fields.Many2one(
        'ai.host', string='AI Host', required=True, ondelete='cascade'
    )


class AiApp(models.Model):
    _name = 'ai.app'
    _description = 'AI Application'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    ai_host_id = fields.Many2one(
        'ai.host', string='AI Host', required=True, ondelete='cascade'
    )
