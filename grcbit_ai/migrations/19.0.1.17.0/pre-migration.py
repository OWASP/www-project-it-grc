def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_integration_data_source'), to_regclass('ai_data_source')")
    lines, sources = cr.fetchone()
    if lines and sources:
        cr.execute("""
            SELECT 1 FROM pg_constraint
             WHERE conrelid = %s::regclass AND confrelid = %s::regclass
               AND contype = 'f'
        """, (lines, sources))
        if cr.fetchone():
            cr.execute("DELETE FROM ai_integration_data_source")
            cr.execute("ALTER TABLE ai_integration_data_source DROP COLUMN data_source_id")
    if sources:
        cr.execute("DELETE FROM ai_data_source")
