from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    obsolete_view = env.ref(
        'grcbit_risk_management.cve_list_cvss_calculator_button',
        raise_if_not_found=False,
    )
    if obsolete_view:
        obsolete_view.unlink()

    cr.execute("SELECT view_id FROM grcbit_rm_216_active_cve_view")
    view_ids = [row[0] for row in cr.fetchall()]
    views = env['ir.ui.view'].browse(view_ids).exists()
    views.write({'active': True})
    cr.execute("DROP TABLE grcbit_rm_216_active_cve_view")
