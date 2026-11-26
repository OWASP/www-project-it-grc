from odoo.addons.grcbit_base.employee_user_migration import clear_employee_references


def migrate(cr, version):
    clear_employee_references(cr, (("isms_kpi", "responsible"),))
