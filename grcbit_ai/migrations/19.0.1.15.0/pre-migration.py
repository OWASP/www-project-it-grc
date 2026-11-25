def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_agent_integration_rel')")
    if cr.fetchone()[0]:
        cr.execute("DELETE FROM ai_agent_integration_rel")

    for source, archive in (
        ("ai_integration", "ai_integration_19_0_1_15_archive"),
        ("ai_host", "ai_host_19_0_1_15_archive"),
        ("ai_knowledge_source", "ai_knowledge_source_19_0_1_15_archive"),
        ("ai_system_knowledge_source_rel", "ai_system_knowledge_source_19_0_1_15_archive"),
        ("ai_knowledge_source_data_inventory_rel", "ai_knowledge_data_19_0_1_15_archive"),
    ):
        cr.execute("SELECT to_regclass(%s), to_regclass(%s)", (source, archive))
        existing, archived = cr.fetchone()
        if existing and not archived:
            cr.execute('CREATE TABLE "%s" AS TABLE "%s"' % (archive, source))

    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_schema = current_schema() AND table_name = 'ai_integration'
           AND column_name = 'target_it_inventory_id'
    """)
    if cr.fetchone():
        cr.execute("""
            CREATE TABLE IF NOT EXISTS ai_integration_it_system_19_0_1_15_legacy AS
            SELECT id AS integration_id, target_it_inventory_id AS it_inventory_id
              FROM ai_integration WHERE target_it_inventory_id IS NOT NULL
        """)
        cr.execute("ALTER TABLE ai_integration DROP COLUMN target_it_inventory_id")

    cr.execute("""
        SELECT column_name FROM information_schema.columns
         WHERE table_schema = current_schema() AND table_name = 'ai_knowledge_source'
           AND column_name IN ('source_type', 'company_id')
    """)
    for (column,) in cr.fetchall():
        cr.execute('ALTER TABLE ai_knowledge_source ALTER COLUMN "%s" DROP NOT NULL' % column)

    cr.execute("""
        DELETE FROM ir_rule WHERE id IN (
            SELECT res_id FROM ir_model_data
             WHERE module = 'grcbit_ai' AND model = 'ir.rule'
               AND name IN ('rule_ai_knowledge_source_company', 'rule_ai_host_company')
        )
    """)
    cr.execute("""
        DELETE FROM ir_model_data WHERE module = 'grcbit_ai' AND model = 'ir.rule'
          AND name IN ('rule_ai_knowledge_source_company', 'rule_ai_host_company')
    """)
