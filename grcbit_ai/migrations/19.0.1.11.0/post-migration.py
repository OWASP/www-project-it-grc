from odoo.addons.grcbit_base.field_label_migration import migrate_field_labels


def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_system_it_inventory_legacy'), to_regclass('ai_system_it_inventory')")
    legacy, target = cr.fetchone()
    if legacy and target:
        cr.execute("""
            INSERT INTO ai_system_it_inventory
                (system_id, it_inventory_id, create_uid, create_date, write_uid, write_date)
            SELECT rel.system_id, rel.it_inventory_id, 1, NOW(), 1, NOW()
              FROM ai_system_it_inventory_legacy AS rel
              JOIN ai_system AS system ON system.id = rel.system_id
              JOIN it_inventory AS inventory ON inventory.id = rel.it_inventory_id
             WHERE NOT EXISTS (
                 SELECT 1 FROM ai_system_it_inventory AS line
                  WHERE line.system_id = rel.system_id
                    AND line.it_inventory_id = rel.it_inventory_id
             )
        """)
    migrate_field_labels(cr, 'grcbit_ai')
