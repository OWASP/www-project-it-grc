def migrate(cr, version):
    cr.execute("""
        DELETE FROM mail_activity
        WHERE res_model_id = (
            SELECT id FROM ir_model WHERE model = 'ai.integration'
        )
    """)
    cr.execute("DELETE FROM mail_followers WHERE res_model = 'ai.integration'")
    cr.execute("DELETE FROM mail_message WHERE model = 'ai.integration'")
    cr.execute("""
        DELETE FROM ai_system_integration_rel
        WHERE integration_id IN (SELECT id FROM ai_integration)
    """)
    cr.execute("DROP TABLE IF EXISTS ai_integration_mcp_tool_rel")
    cr.execute("DROP TABLE IF EXISTS ai_integration_business_process_rel")
    cr.execute("DROP TABLE ai_integration CASCADE")
