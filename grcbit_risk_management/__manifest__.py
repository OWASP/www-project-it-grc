# -*- coding: utf-8 -*-
{
    'name': "GRCBIT RISK MANAGEMENT",
    'summary': "grc4ciso",
    'description': "grc4ciso",
    'author':"grc4ciso",
    'website': "https://grc4ciso.com/",
    'category': 'grc4ciso',
    'version': '19.0.2.10.0',
    'depends': [
        'base',
        'hr',
        'grcbit_base',
        #'grcbit_iso27001',
    ],
    'external_dependencies': {'python': ['cvss', 'json2table', 'requests']},

    # always loaded
    'data': [
        #security
        'security/res_groups.xml',
        'security/ir.model.access.csv',
        'security/threat/ir.model.access.csv',
        'security/vulnerability/ir.model.access.csv',
        'security/cvss/ir.model.access.csv',

        #data
        'data/impact_level_data.xml',
        'data/organizational_issue_category_data.xml',
        'data/probability_level_data.xml',
        'data/risk_classification_data.xml',
        'data/risk_level_data.xml',
        'data/inherent_risk_level_data.xml',
        'data/control_design_criteria_data.xml',
        'data/control_evaluation_criteria_data.xml',
        'data/residual_risk_level_data.xml',

        #views
        'views/risk_management_views.xml',
        'views/controls_views.xml',
        'views/company_product_service_views.xml',
        'views/organizational_issue_category_views.xml',
        'views/menuitems.xml',
        'views/ir_sequence.xml',

        #reports
        'reports/report_risk_factor.xml',
        'views/threat_views.xml',
        'views/threat_risk_views.xml',
        'views/threat_menuitems.xml',
        'views/vulnerability_views.xml',
        'views/vulnerability_risk_views.xml',
        'views/vulnerability_templates.xml',
        'wizard/cvss_calculator_view.xml',
        'views/cvss_risk_views.xml',
        'reports/report_cvss.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'grcbit_risk_management/static/src/css/control_style.css',
            'grcbit_risk_management/static/src/js/risk_level_many2one.js',
            'grcbit_risk_management/static/src/xml/risk_level_many2one.xml',
        ],
    },
    'installable': True,
    'application': True,
}
