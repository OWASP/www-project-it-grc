from odoo import fields, models


class LlmModel(models.Model):
    _name = 'llm.model'
    _description = 'LLM Model'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(string='LLM Model', required=True)
    description = fields.Text()
    active = fields.Boolean(default=True)


class McpClientCapability(models.Model):
    _name = 'mcp.client.capability'
    _description = 'MCP Client Capability'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(required=True)
    description = fields.Text()
    active = fields.Boolean(default=True)


class AiApp(models.Model):
    _name = 'ai.app'
    _description = 'AI Application'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(required=True)
    description = fields.Text()
    active = fields.Boolean(default=True)


class AiUseCase(models.Model):
    _name = 'ai.use.case'
    _description = 'AI Use Case'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(required=True)
    description = fields.Text()
    business_process_ids = fields.Many2many(
        'business.process', 'ai_use_case_business_process_rel', 'use_case_id',
        'business_process_id', string='Business Processes',
    )
    risk_id = fields.Many2one('risk.level', string='Risk', ondelete='restrict')
    risk_value = fields.Integer(related='risk_id.value')
    data_inventory_ids = fields.Many2many(
        'data.inventory', 'ai_use_case_data_inventory_rel', 'use_case_id',
        'data_inventory_id', string='Data Inventory',
    )
