from odoo.addons.grcbit_base.field_label_migration import migrate_field_labels


def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_integration_it_system_19_0_1_15_legacy')")
    if cr.fetchone()[0]:
        cr.execute("""
            INSERT INTO ai_integration_it_system (integration_id, it_inventory_id, create_uid, create_date, write_uid, write_date)
            SELECT legacy.integration_id, legacy.it_inventory_id, 1, NOW(), 1, NOW()
              FROM ai_integration_it_system_19_0_1_15_legacy AS legacy
              JOIN ai_integration AS integration ON integration.id = legacy.integration_id
              JOIN it_inventory AS inventory ON inventory.id = legacy.it_inventory_id
             WHERE NOT EXISTS (
                 SELECT 1 FROM ai_integration_it_system AS line
                  WHERE line.integration_id = legacy.integration_id
                    AND line.it_inventory_id = legacy.it_inventory_id
             )
        """)
    migrate_field_labels(cr, 'grcbit_ai')
