from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    scans = env["mcp.server.scan"].search([("findings_json", "!=", False)])
    scans._create_findings_from_json()
