from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    menu = env.ref('grcbit_iso27001.menu_isms_issue_category', raise_if_not_found=False)
    if menu:
        menu.unlink()
