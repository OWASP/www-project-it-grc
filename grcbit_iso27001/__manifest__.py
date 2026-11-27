# -*- coding: utf-8 -*-
{
    'name': "GRCBIT ISO27001",
    'summary': "grc4ciso",
    'description': "grc4ciso",
    'author':"grc4ciso",
    'website': "https://grc4ciso.com/",
    'category': 'grc4ciso',
    'version': '19.0.1.0.21',
    'license': 'LGPL-3',
    'depends': [
        #'web',
        #'project',
        #'mass_mailing',
        'grcbit_base',
        'grcbit_risk_management',
    ],

    # always loaded
    'data': [
        #security
        #'security/res_groups.xml',
        'security/ir.model.access.csv',

        #data
        'data/isms_raci_assignment_data.xml',
        'data/control_type_data.xml',
        'data/control_category_data.xml',
        'data/cybersecurity_concept_data.xml',
        'data/operational_capability_data.xml',
        'data/security_domain_data.xml',
        'data/security_property_data.xml',
        'data/iso_control_catalog.xml',
        
        #views
        'views/iso_views.xml',
        'views/grcbit_base_views.xml',
        'views/isms_profile_views.xml',

        #reports
        'reports/report_statement_applicability.xml',
        'reports/summary_report_statement_applicability.xml',
    ],
    'assets': {
        'web.assets_common': [
            'grcbit_iso27001/static/src/css/iso_style.css',
            
        ],
    },
    'installable': True,
    'application': True, 
}
