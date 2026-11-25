from odoo import SUPERUSER_ID, api
from odoo.addons.grcbit_base.field_label_migration import migrate_field_labels


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    sequence = env['ir.sequence']
    for record in env['common.vulnerability.exposure'].with_context(active_test=False).search(
        [('name', '=', False)], order='id',
    ):
        name = sequence.next_by_code('cve.exposure.sequence')
        if not name:
            raise RuntimeError("The CVE ID sequence is not configured.")
        record.write({'name': name})
    migrate_field_labels(cr, 'grcbit_risk_management')
