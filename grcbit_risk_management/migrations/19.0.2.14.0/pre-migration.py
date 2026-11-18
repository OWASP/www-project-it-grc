from psycopg2 import sql


def migrate(cr, version):
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_schema = current_schema()
           AND table_name = 'common_vulnerability_exposure'
           AND column_name = 'it_component_id'
    """)
    if not cr.fetchone():
        return
    cr.execute("""
        ALTER TABLE common_vulnerability_exposure
        RENAME COLUMN it_component_id TO legacy_it_component_id
    """)
    cr.execute("""
        ALTER TABLE common_vulnerability_exposure
        ALTER COLUMN legacy_it_component_id DROP NOT NULL
    """)
    cr.execute("""
        SELECT constraint_row.conname
          FROM pg_constraint constraint_row
          JOIN pg_attribute attribute
            ON attribute.attrelid = constraint_row.conrelid
           AND attribute.attnum = ANY(constraint_row.conkey)
         WHERE constraint_row.conrelid = 'common_vulnerability_exposure'::regclass
           AND constraint_row.contype = 'f'
           AND attribute.attname = 'legacy_it_component_id'
    """)
    for (constraint,) in cr.fetchall():
        cr.execute(sql.SQL("ALTER TABLE {} DROP CONSTRAINT {}").format(
            sql.Identifier('common_vulnerability_exposure'), sql.Identifier(constraint),
        ))
