def migrate(cr, version):
    for table, field in (
        ('organizational_issue', 'impact'),
        ('organizational_stakeholder', 'communication'),
        ('organizational_requirement', 'justification'),
    ):
        cr.execute("""
            SELECT 1 FROM information_schema.columns
             WHERE table_name = %s AND column_name = %s
        """, (table, field))
        if cr.fetchone():
            cr.execute(f'ALTER TABLE "{table}" RENAME COLUMN "{field}" TO "legacy_{field}"')
