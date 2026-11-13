from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env.flush_all()
    env.invalidate_all()
    risks = env['risk.factor'].with_context(active_test=False).search([])
    risks._recompute_residual_risk()
    env.flush_all()
