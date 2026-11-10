# -*- coding: utf-8 -*-
{
    'name': 'GRCBIT AI',
    'summary': 'Manage MCP server configurations',
    'description': 'Stores MCP server names, endpoints, and descriptions.',
    'author': 'grc4ciso',
    'website': 'https://grc4ciso.com/',
    'category': 'grc4ciso',
    'version': '19.0.1.0.0',
    'depends': ['base', 'mail', 'hr'],
    'external_dependencies': {'python': ['requests']},
    'data': [
        'security/res_groups.xml',
        'security/agentsec_security.xml',
        'security/ir.model.access.csv',
        'data/mcp_security_rule_data.xml',
        'views/mcp_security_rule_views.xml',
        'views/mcp_server_views.xml',
        'views/llm_model_views.xml',
        'views/ai_host_views.xml',
    ],
    'installable': True,
    'application': True,
}
