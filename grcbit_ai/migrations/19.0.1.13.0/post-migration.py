def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_integration_agent_legacy')")
    if cr.fetchone()[0]:
        cr.execute("DROP TABLE ai_integration_agent_legacy")
