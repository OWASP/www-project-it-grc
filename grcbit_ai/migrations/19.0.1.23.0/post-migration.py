from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {"active_test": False})
    servers = env["mcp.server"].search([])
    servers._compute_mcp_lethal_trifecta()
    servers._compute_risk_level()
