# -*- coding: utf-8 -*-
{
    'name': "GRCBIT CVSS",
    'summary': "grc4ciso",
    'description': "grc4ciso",
    'author':"grc4ciso",
    'website': "https://grc4ciso.com/",
    'category': 'grc4ciso',
    'version': '19.0.1.0.1',
    'depends': [
        'grcbit_risk_management',
        'grcbit_vulnerability_management',
    ],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'wizard/cvss_calculator_view.xml',
        'views/risk_factor_views.xml',
        'reports/report_risk_factor_inherit.xml',
    ],
    'installable': True,
    'application': True,
}
