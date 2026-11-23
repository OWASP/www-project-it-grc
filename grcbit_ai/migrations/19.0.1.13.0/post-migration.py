def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_integration_agent_legacy')")
    if cr.fetchone()[0]:
        cr.execute("""
            INSERT INTO ai_agent_integration_rel (agent_id, integration_id)
            SELECT legacy.agent_id, legacy.integration_id
              FROM ai_integration_agent_legacy AS legacy
              JOIN ai_agent AS agent ON agent.id = legacy.agent_id
              JOIN ai_integration AS integration ON integration.id = legacy.integration_id
            ON CONFLICT DO NOTHING
        """)
        cr.execute("DROP TABLE ai_integration_agent_legacy")
