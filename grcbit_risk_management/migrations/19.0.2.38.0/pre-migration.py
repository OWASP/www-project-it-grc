from odoo.addons.grcbit_base.employee_user_migration import clear_employee_references


def migrate(cr, version):
    clear_employee_references(cr, (
        ("organizational_profile", "approved_by_id"),
        ("company_objective", "owner_id"),
        ("company_risk", "owner_id"),
        ("risk_factor", "responsible"),
        ("risk_factor", "approved_by_id"),
        ("activity_control", "responsible_id"),
        ("control_design", "responsible_id"),
        ("control_design", "approved_by_id"),
    ), (
        "risk_factor_review_employee_rel",
        "risk_factor_obsoleted_employee_rel",
        "control_design_review_employee_rel",
        "control_design_obsoleted_employee_rel",
    ))
