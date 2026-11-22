def migrate(cr, version):
    for table, field in (
        ('organizational_issue', 'relevance'),
        ('organizational_requirement', 'status'),
        ('company_product_service', 'criticality'),
        ('company_product_service', 'dependencies'),
    ):
        cr.execute("""
            SELECT 1
              FROM information_schema.columns
             WHERE table_name = %s AND column_name = %s
        """, (table, field))
        if not cr.fetchone():
            continue
        legacy_field = 'legacy_' + field
        cr.execute("""
            SELECT 1
              FROM information_schema.columns
             WHERE table_name = %s AND column_name = %s
        """, (table, legacy_field))
        if not cr.fetchone():
            cr.execute(
                'ALTER TABLE "{}" RENAME COLUMN "{}" TO "{}"'.format(
                    table, field, legacy_field,
                )
            )
