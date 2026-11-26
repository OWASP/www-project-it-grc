from odoo.addons.grcbit_base.employee_user_migration import clear_employee_references


def migrate(cr, version):
    clear_employee_references(cr, (
        ("ai_system", "owner_id"),
        ("ai_system", "technical_owner"),
        ("ai_system_it_component", "responsible"),
        ("ai_agent", "owner_id"),
        ("ai_agent", "technical_owner_id"),
        ("mcp_server", "owner_id"),
    ))
