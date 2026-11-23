def migrate(cr, version):
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_schema = current_schema()
           AND table_name = 'ai_integration' AND column_name = 'agent_id'
    """)
    if cr.fetchone():
        cr.execute("""
            CREATE TABLE ai_integration_agent_legacy AS
            SELECT id AS integration_id, agent_id
              FROM ai_integration WHERE agent_id IS NOT NULL
        """)
        cr.execute("ALTER TABLE ai_integration DROP COLUMN agent_id")
