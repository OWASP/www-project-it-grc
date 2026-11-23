# -*- coding: utf-8 -*-
{
    'name': 'GRCBIT AI',
    'summary': 'grc4ciso',
    'description': 'grc4ciso',
    'author': 'grc4ciso',
    'website': 'https://grc4ciso.com/',
    'category': 'grc4ciso',
    'version': '19.0.1.14.1',
    'depends': ['base', 'mail', 'hr', 'grcbit_base', 'grcbit_risk_management'],
    'external_dependencies': {'python': ['requests']},
    'data': [
        'security/res_groups.xml',
        'security/agentsec_security.xml',
        'security/ai_host_security.xml',
        'security/ir.model.access.csv',
        'security/ai_architecture_security.xml',
        'data/mcp_security_rule_data.xml',
        'views/mcp_server_views.xml',
        'views/mcp_security_rule_views.xml',
        'views/llm_model_views.xml',
        'views/ai_host_views.xml',
        'views/ai_architecture_views.xml',
        'views/related_form_views.xml',
        'views/risk_factor_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'grcbit_ai/static/src/css/form_width.css',
        ],
    },
    'installable': True,
    'application': True,
}
