from odoo.addons.grcbit_base.employee_user_migration import clear_employee_references


def migrate(cr, version):
    clear_employee_references(cr, (
        ("it_inventory", "responsible"),
        ("data_inventory", "owner"),
        ("physical_location", "point_of_contact"),
        ("business_process", "process_owner"),
        ("it_inventory_it_component", "responsible"),
    ))
