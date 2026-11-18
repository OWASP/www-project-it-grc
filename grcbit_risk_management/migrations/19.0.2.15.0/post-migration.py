from odoo import SUPERUSER_ID, api
from odoo.exceptions import UserError


def migrate(cr, version):
    cr.execute("SELECT to_regclass('grcbit_rm_215_risk_cve_links')")
    if cr.fetchone()[0]:
        cr.execute("SELECT to_regclass('risk_factor_common_vulnerability_exposure_rel')")
        if not cr.fetchone()[0]:
            raise UserError(
                "Could not migrate risk-factor CVE links: the new relation table "
                "risk_factor_common_vulnerability_exposure_rel was not created."
            )

        cr.execute("""
            INSERT INTO risk_factor_common_vulnerability_exposure_rel
                (risk_factor_id, vulnerability_id)
            SELECT links.risk_factor_id, links.vulnerability_id
            FROM grcbit_rm_215_risk_cve_links links
            JOIN risk_factor risks ON risks.id = links.risk_factor_id
            JOIN common_vulnerability_exposure vulnerabilities
              ON vulnerabilities.id = links.vulnerability_id
            ON CONFLICT DO NOTHING
        """)
        cr.execute("DROP TABLE grcbit_rm_215_risk_cve_links")

    env = api.Environment(cr, SUPERUSER_ID, {})
    obsolete_records = (
        "cve_list_cvss_calculator_button",
        "access_risk_factor_vulnerability_management_group_grc_admin",
        "access_risk_factor_vulnerability_management_group_grc_consultant",
        "access_risk_factor_vulnerability_management_group_asset_management",
        "access_risk_factor_vulnerability_management_group_risk_management",
        "access_risk_factor_vulnerability_management_group_isms",
        "access_risk_factor_vulnerability_management_group_control",
        "access_risk_factor_vulnerability_management_group_compliance",
        "access_risk_factor_vulnerability_management_group_guest",
    )
    for xmlid in obsolete_records:
        record = env.ref(
            "grcbit_risk_management.%s" % xmlid,
            raise_if_not_found=False,
        )
        if record:
            record.unlink()
