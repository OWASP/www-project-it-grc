def migrate(cr, version):
    cr.execute("""
        CREATE TABLE it_environment (
            id SERIAL PRIMARY KEY,
            name JSONB NOT NULL,
            active BOOLEAN DEFAULT TRUE,
            create_uid INTEGER,
            create_date TIMESTAMP,
            write_uid INTEGER,
            write_date TIMESTAMP
        )
    """)
    environments = {}
    for key, name, xmlid in (
        ('prod', 'Production', 'it_environment_production'),
        ('dev', 'Development', 'it_environment_development'),
        ('stg', 'Staging', 'it_environment_staging'),
    ):
        cr.execute(
            "INSERT INTO it_environment (name, active) VALUES (jsonb_build_object('en_US', %s::text), true) RETURNING id",
            [name],
        )
        environments[key] = cr.fetchone()[0]
        cr.execute(
            """INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
               VALUES ('grcbit_base', %s, 'it.environment', %s, true)""",
            [xmlid, environments[key]],
        )

    cr.execute("SELECT DISTINCT environment FROM it_inventory WHERE environment IS NOT NULL")
    for (key,) in cr.fetchall():
        if key not in environments:
            cr.execute(
                "INSERT INTO it_environment (name, active) VALUES (jsonb_build_object('en_US', %s::text), true) RETURNING id",
                [key],
            )
            environments[key] = cr.fetchone()[0]

    cr.execute("ALTER TABLE it_inventory ADD COLUMN environment_new INTEGER")
    for key, record_id in environments.items():
        cr.execute(
            "UPDATE it_inventory SET environment_new = %s WHERE environment = %s",
            [record_id, key],
        )
    cr.execute(
        "UPDATE it_inventory SET environment_new = %s WHERE environment IS NULL",
        [environments['prod']],
    )
    cr.execute("ALTER TABLE it_inventory DROP COLUMN environment")
    cr.execute("ALTER TABLE it_inventory RENAME COLUMN environment_new TO environment")
