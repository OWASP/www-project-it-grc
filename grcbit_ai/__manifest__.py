# -*- coding: utf-8 -*-
{
    'name': 'GRCBIT AI',
    'summary': 'grc4ciso',
    'description': 'grc4ciso',
    'author': 'grc4ciso',
    'website': 'https://grc4ciso.com/',
    'category': 'grc4ciso',
    'version': '19.0.1.1.0',
    'depends': ['base', 'mail', 'hr', 'grcbit_base'],
    'external_dependencies': {'python': ['requests']},
    'data': [
        'security/res_groups.xml',
        'security/agentsec_security.xml',
        'security/ai_host_security.xml',
        'security/ir.model.access.csv',
        'data/mcp_security_rule_data.xml',
        'views/mcp_server_views.xml',
        'views/mcp_security_rule_views.xml',
        'views/mcp_server_ai_host_views.xml',
        'views/ai_host_mcp_connection_views.xml',
        'views/llm_model_views.xml',
        'views/ai_host_views.xml',
        'views/it_inventory_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'grcbit_ai/static/src/css/form_width.css',
        ],
    },
    'installable': True,
    'application': True,
}
