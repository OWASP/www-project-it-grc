import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def _column_exists(cr, table, column):
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_schema = current_schema() AND table_name = %s AND column_name = %s
    """, (table, column))
    return bool(cr.fetchone())


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    if _column_exists(cr, "organizational_issue", "legacy_category"):
        cr.execute("SELECT id, legacy_category FROM organizational_issue WHERE legacy_category IS NOT NULL")
        for issue_id, old_category in cr.fetchall():
            category = env.ref(
                "grcbit_risk_management.issue_category_" + old_category,
                raise_if_not_found=False,
            )
            if not category:
                category = env["organizational.issue.category"].search([("name", "=", old_category)], limit=1)
                if not category:
                    category = env["organizational.issue.category"].create({"name": old_category})
            cr.execute("UPDATE organizational_issue SET category = %s WHERE id = %s", (category.id, issue_id))
        cr.execute("SELECT id FROM organizational_issue WHERE category IS NULL")
        missing_ids = [row[0] for row in cr.fetchall()]
        if missing_ids:
            category = env.ref("grcbit_risk_management.issue_category_other")
            cr.execute("UPDATE organizational_issue SET category = %s WHERE id = ANY(%s)", (category.id, missing_ids))
            _logger.warning("%s issues without a legacy category were assigned 'Other'", len(missing_ids))
        cr.execute("ALTER TABLE organizational_issue ALTER COLUMN category SET NOT NULL")

    for table, column, level_table in (
        ("company_risk", "likelihood", "probability_level"),
        ("company_risk", "impact", "impact_level"),
    ):
        legacy = "legacy_" + column
        if _column_exists(cr, table, legacy):
            cr.execute(f"""
                UPDATE {table} AS risk SET {column} = level.id
                  FROM {level_table} AS level
                 WHERE risk.{legacy} = level.value::text
            """)
            cr.execute(f"SELECT count(*) FROM {table} WHERE {legacy} IS NOT NULL AND {column} IS NULL")
            missing = cr.fetchone()[0]
            if missing:
                _logger.warning("%s records have an unmapped legacy %s; the old value is retained in %s", missing, column, legacy)

    for table, field, legacy_user, legacy_login in (
        ("organizational_profile", "approved_by_id", "legacy_approver_user_id", "legacy_approver_login"),
        ("company_objective", "owner_id", "legacy_owner_user_id", "legacy_owner_login"),
        ("company_risk", "owner_id", "legacy_owner_user_id", "legacy_owner_login"),
    ):
        if not _column_exists(cr, table, legacy_user):
            continue
        if table == "organizational_profile":
            company = "COALESCE(record.legacy_company_id, users.company_id)"
            joins = ""
        else:
            company = "COALESCE(profile.legacy_company_id, users.company_id)"
            joins = "LEFT JOIN organizational_profile profile ON profile.id = record.profile_id"
        cr.execute(f"""
            UPDATE {table} AS target
               SET {field} = employee.id
              FROM {table} AS record
              JOIN res_users AS users ON users.id = record.{legacy_user}
              {joins}
              JOIN hr_employee AS employee ON employee.user_id = users.id AND employee.company_id = {company}
             WHERE target.id = record.id
        """)
        cr.execute(f"""
            UPDATE {table} AS record SET {legacy_login} = users.login
              FROM res_users AS users
             WHERE users.id = record.{legacy_user} AND record.{field} IS NULL
        """)
        cr.execute(f"SELECT count(*) FROM {table} WHERE {legacy_user} IS NOT NULL AND {field} IS NULL")
        missing = cr.fetchone()[0]
        if missing:
            _logger.warning("%s %s records have no matching employee; the previous user is retained", missing, table)
