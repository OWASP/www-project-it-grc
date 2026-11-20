def migrate(cr, version):
    cr.execute("SELECT to_regclass('control_design_iso_control_rel')")
    if not cr.fetchone()[0]:
        return

    cr.execute("""
        SELECT rel.iso_control_id
          FROM control_design_iso_control_rel rel
          LEFT JOIN iso_control control ON control.id = rel.iso_control_id
         WHERE control.id IS NULL OR control.control_category_id IS NULL
         LIMIT 1
    """)
    invalid = cr.fetchone()
    if invalid:
        raise ValueError(
            "Cannot migrate control design: ISO control %s has no category." % invalid[0]
        )

    cr.execute("""
        CREATE TABLE IF NOT EXISTS control_design_control_category_rel (
            control_design_id integer NOT NULL REFERENCES control_design(id) ON DELETE CASCADE,
            control_category_id integer NOT NULL REFERENCES control_category(id) ON DELETE CASCADE,
            PRIMARY KEY (control_design_id, control_category_id)
        )
    """)
    cr.execute("""
        CREATE INDEX IF NOT EXISTS control_design_category_reverse_idx
            ON control_design_control_category_rel (control_category_id, control_design_id)
    """)
    cr.execute("""
        INSERT INTO control_design_control_category_rel (control_design_id, control_category_id)
        SELECT DISTINCT rel.control_design_id, control.control_category_id
          FROM control_design_iso_control_rel rel
          JOIN iso_control control ON control.id = rel.iso_control_id
        ON CONFLICT DO NOTHING
    """)
