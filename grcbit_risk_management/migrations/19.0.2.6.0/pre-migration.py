from psycopg2 import sql


def migrate(cr, version):
    for table, old, legacy in (
        ("organizational_profile", "company_id", "legacy_company_id"),
        ("organizational_profile", "owner_id", "legacy_owner_user_id"),
        ("organizational_profile", "approved_by_id", "legacy_approver_user_id"),
        ("organizational_issue", "category", "legacy_category"),
        ("organizational_issue", "owner_id", "legacy_owner_user_id"),
        ("organizational_stakeholder", "owner_id", "legacy_owner_user_id"),
        ("organizational_requirement", "owner_id", "legacy_owner_user_id"),
        ("company_product_service", "owner_id", "legacy_owner_user_id"),
        ("company_objective", "owner_id", "legacy_owner_user_id"),
        ("company_risk", "owner_id", "legacy_owner_user_id"),
        ("company_risk", "likelihood", "legacy_likelihood"),
        ("company_risk", "impact", "legacy_impact"),
        ("company_risk", "residual_risk", "legacy_residual_risk"),
    ):
        cr.execute("""
            SELECT 1 FROM information_schema.columns
             WHERE table_schema = current_schema() AND table_name = %s AND column_name = %s
        """, (table, old))
        if cr.fetchone():
            cr.execute(f'ALTER TABLE "{table}" RENAME COLUMN "{old}" TO "{legacy}"')
            cr.execute(f'ALTER TABLE "{table}" ALTER COLUMN "{legacy}" DROP NOT NULL')
            cr.execute("""
                SELECT constraint_row.conname
                  FROM pg_constraint constraint_row
                  JOIN pg_attribute attribute
                    ON attribute.attrelid = constraint_row.conrelid
                   AND attribute.attnum = ANY(constraint_row.conkey)
                 WHERE constraint_row.conrelid = %s::regclass
                   AND constraint_row.contype = 'f' AND attribute.attname = %s
            """, (table, legacy))
            for (constraint,) in cr.fetchall():
                cr.execute(sql.SQL("ALTER TABLE {} DROP CONSTRAINT {}").format(
                    sql.Identifier(table), sql.Identifier(constraint),
                ))
