def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_system_it_inventory_rel')")
    if cr.fetchone()[0]:
        cr.execute("ALTER TABLE ai_system_it_inventory_rel RENAME TO ai_system_it_inventory_legacy")
