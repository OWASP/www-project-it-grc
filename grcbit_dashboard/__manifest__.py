{
    'name': 'GRCBIT Dashboard',
    'summary': 'Executive GRC dashboards',
    'version': '19.0.1.3.0',
    'license': 'LGPL-3',
    'author': 'grc4ciso',
    'website': 'https://grc4ciso.com/',
    'category': 'grc4ciso',
    'depends': ['web', 'grcbit_risk_management', 'grcbit_compliance'],
    'data': ['views/dashboard_views.xml'],
    'assets': {
        'web.assets_backend': [
            'grcbit_dashboard/static/src/dashboard_colors.js',
            'grcbit_dashboard/static/src/dashboard.js',
            'grcbit_dashboard/static/src/dashboard.xml',
            'grcbit_dashboard/static/src/dashboard.scss',
        ],
        'web.assets_unit_tests': [
            'grcbit_dashboard/static/tests/dashboard.test.js',
        ],
    },
    'installable': True,
    'application': False,
}
