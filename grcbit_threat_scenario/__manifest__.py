# -*- coding: utf-8 -*-
{
    'name': "GRCBIT THREAT SCENARIO",
    'summary': "grc4ciso",
    'description': "grc4ciso",
    'author':"grc4ciso",
    'website': "https://grc4ciso.com/",
    'category': 'grc4ciso',
    'version': '19.0.1.0.1',
    'depends': [
        'base',
        'grcbit_base',
        'grcbit_risk_management',
    ],

    # always loaded
    'data': [
        #security
        'security/ir.model.access.csv',

        #views
        'views/views.xml',
        'views/risk_management_views.xml',
        'views/menuitems.xml',
    ],
    'installable': True,
    'application': True,
}
