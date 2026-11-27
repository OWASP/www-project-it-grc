# -*- coding: utf-8 -*-
{
    'name': "GRCBIT BASE",
    'summary': "grc4ciso",
    'description': "grc4ciso",
    'author':"grc4ciso",
    'website': "https://grc4ciso.com/",
    'category': 'grc4ciso',
    'version': '19.0.1.0.26',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'hr',
        'mail',
        'spreadsheet_dashboard',
    ],

    'data': [
        'security/res_groups.xml',
        'security/roles.xml',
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
            'grcbit_base/static/src/js/relational_fields.js',
            'grcbit_base/static/src/js/data_classification_many2one.js',
            'grcbit_base/static/src/js/full_date.js',
            'grcbit_base/static/src/xml/data_classification_many2one.xml',
            'grcbit_base/static/src/css/selection.css',
        ],
        'web.assets_unit_tests': [
            'grcbit_base/static/tests/selection.test.js',
            'grcbit_base/static/tests/selection_field.test.js',
        ]
    },
    'installable': True,
    'application': True,
}
