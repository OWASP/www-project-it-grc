def migrate(cr, version):
    cr.execute("ALTER TABLE ai_agent DROP COLUMN IF EXISTS company_id")
    cr.execute("ALTER TABLE ai_agent DROP COLUMN IF EXISTS status")
