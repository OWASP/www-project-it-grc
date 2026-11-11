# -*- coding: utf-8 -*-
{
    'name': "GRCBIT COMPLIANCE",
    'summary': "grc4ciso",
    'description': "grc4ciso",
    'author':"grc4ciso",
    'website': "https://grc4ciso.com/",
    'category': 'grc4ciso',
    'version': '19.0.1.0.1',
    'depends': [
        'grcbit_base',
        'grcbit_iso27001',
    ],

    # always loaded
    'data': [
        #security
        'security/ir.model.access.csv',

        #data
        # 'data/compliance.version.csv',
        # 'data/compliance.control.objective.csv',
        # 'data/compliance.control.csv',

        #reports
        'reports/report_compliance.xml',

        #views
        'views/compliance_views.xml',
        'views/data_inventory_views.xml',
    ],
    'assets': {
        'web.assets_common': [
            'grcbit_compliance/static/src/css/compliance_style.css',
            
        ],
    },
    'installable': True,
    'application': True,
}
