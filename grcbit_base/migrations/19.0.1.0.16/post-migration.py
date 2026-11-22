def migrate(cr, version):
    cr.execute("""
        INSERT INTO data_inventory_physical_location
            (data_inventory_id, physical_location_id, create_uid, create_date, write_uid, write_date)
        SELECT data_inventory_id, physical_location_id, 1, now(), 1, now()
          FROM data_inventory_physical_location_rel
        ON CONFLICT (data_inventory_id, physical_location_id) DO NOTHING
    """)
