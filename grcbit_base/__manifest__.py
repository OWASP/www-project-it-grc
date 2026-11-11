# -*- coding: utf-8 -*-
{
    'name': "GRCBIT BASE",
    'summary': "grc4ciso",
    'description': "grc4ciso",
    'author':"grc4ciso",
    'website': "https://grc4ciso.com/",
    'category': 'grc4ciso',
    'version': '19.0.1.0.4',
    'depends': [
        'base',
        'hr',
        'mail',
    ],

    'data': [
        'security/res_groups.xml',
        'security/ir.model.access.csv',
        'data/data.classification.csv',
        'data/it.components.csv',
        'data/tcp.ports.csv',
        'data/it_environment_data.xml',
        'views/asset_management_views.xml',
        'views/menuitems.xml',
        'views/settings_views.xml',
    ],
    'assets':{
        'web.assets_backend':[
            'grcbit_base/static/src/js/user_menu_items.js',
            'grcbit_base/static/src/js/many2many_tags.js',
        ]
    },
    'installable': True,
    'application': True,
}
