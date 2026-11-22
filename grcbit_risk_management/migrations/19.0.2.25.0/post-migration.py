from odoo.addons.grcbit_base.field_label_migration import migrate_field_labels


def migrate(cr, version):
    migrate_field_labels(cr, 'grcbit_risk_management')
