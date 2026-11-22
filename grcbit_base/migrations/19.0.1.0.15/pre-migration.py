def migrate(cr, version):
    cr.execute("""
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'physical_location' AND column_name = 'point_of_contact'
          AND data_type IN ('character varying', 'text')
    """)
    if cr.fetchone():
        cr.execute("""
            ALTER TABLE physical_location
            RENAME COLUMN point_of_contact TO legacy_point_of_contact
        """)
