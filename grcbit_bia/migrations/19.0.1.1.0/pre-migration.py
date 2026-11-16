from psycopg2 import sql


def migrate(cr, version):
    mapping = {}
    for old, new in (("low", 2), ("medium", 3), ("high", 4), ("critical", 5)):
        cr.execute(
            """SELECT old.res_id, new.res_id
                 FROM ir_model_data old
                 JOIN ir_model_data new ON new.module = 'grcbit_risk_management'
                  AND new.name = %s AND new.model = 'impact.level'
                WHERE old.module = 'grcbit_bia' AND old.name = %s
                  AND old.model = 'grc.bia.impact.level'""",
            (f"impact_level_{new}", f"level_{old}"),
        )
        row = cr.fetchone()
        if not row:
            raise ValueError(f"Cannot migrate BIA impact level {old}: catalog record missing.")
        mapping[row[0]] = row[1]

    cr.execute("SELECT id FROM grc_bia_impact_level WHERE id NOT IN %s", (tuple(mapping),))
    if cr.fetchone():
        raise ValueError(
            "Custom BIA impact levels require a manual migration before upgrading grcbit_bia."
        )

    for table, column in (
        ("grc_bia_impact_assessment", "impact_level_id"),
        ("grc_bia_analysis", "maximum_impact_level_id"),
    ):
        cr.execute(
            sql.SQL("SELECT DISTINCT {} FROM {} WHERE {} IS NOT NULL").format(
                sql.Identifier(column), sql.Identifier(table), sql.Identifier(column)
            )
        )
        if any(row[0] not in mapping for row in cr.fetchall()):
            raise ValueError(f"Cannot migrate unknown BIA impact level in {table}.{column}.")
        cr.execute(
            """SELECT con.conname FROM pg_constraint con
                 JOIN pg_class tab ON tab.oid = con.conrelid
                 JOIN pg_attribute attr ON attr.attrelid = tab.oid AND attr.attnum = ANY(con.conkey)
                WHERE con.contype = 'f' AND tab.oid = %s::regclass AND attr.attname = %s""",
            (table, column),
        )
        for (constraint,) in cr.fetchall():
            cr.execute(sql.SQL("ALTER TABLE {} DROP CONSTRAINT {}").format(
                sql.Identifier(table), sql.Identifier(constraint)
            ))
        cr.execute(
            sql.SQL("UPDATE {} AS target SET {} = mapping.new_id "
                    "FROM (VALUES %s, %s, %s, %s) AS mapping(old_id, new_id) "
                    "WHERE target.{} = mapping.old_id").format(
                sql.Identifier(table), sql.Identifier(column), sql.Identifier(column)
            ),
            tuple(mapping.items()),
        )

    cr.execute("""
        UPDATE grc_bia_impact_assessment assessment
           SET impact_score = level.value, is_unacceptable = level.value >= 4
          FROM impact_level level
         WHERE level.id = assessment.impact_level_id
    """)
    cr.execute("""
        UPDATE grc_bia_analysis analysis
           SET maximum_impact_score = level.value
          FROM impact_level level
         WHERE level.id = analysis.maximum_impact_level_id
    """)
