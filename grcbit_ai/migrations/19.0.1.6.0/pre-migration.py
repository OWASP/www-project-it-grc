def migrate(cr, version):
    cr.execute("DROP TABLE IF EXISTS ai_integration_business_process_rel")
    cr.execute("ALTER TABLE ai_integration DROP COLUMN IF EXISTS notes")
