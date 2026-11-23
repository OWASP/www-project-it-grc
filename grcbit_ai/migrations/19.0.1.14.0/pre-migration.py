def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_system_application_rel'), to_regclass('ai_system_application_legacy')")
    source, backup = cr.fetchone()
    if source and not backup:
        cr.execute("""
            CREATE TABLE ai_system_application_legacy AS
            SELECT system_id, application_id FROM ai_system_application_rel
        """)
    cr.execute("SELECT to_regclass('ai_system_it_inventory'), to_regclass('ai_system_it_inventory_archive')")
    source, backup = cr.fetchone()
    if source and not backup:
        cr.execute("""
            CREATE TABLE ai_system_it_inventory_archive AS
            SELECT * FROM ai_system_it_inventory
        """)
