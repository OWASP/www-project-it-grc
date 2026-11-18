def migrate(cr, version):
    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'ai_agent'
    """)
    columns = {row[0] for row in cr.fetchall()}

    if "autonomy_level" in columns:
        cr.execute("""
            UPDATE ai_agent
            SET autonomy_level = CASE autonomy_level
                WHEN 'supervised' THEN 'supervised_action'
                WHEN 'semi_autonomous' THEN 'conditional_autonomy'
                WHEN 'autonomous' THEN 'high_autonomy'
                ELSE autonomy_level
            END
            WHERE autonomy_level IN ('supervised', 'semi_autonomous', 'autonomous')
        """)

    if "human_approval_required" in columns and "human_oversight_required" not in columns:
        cr.execute("""
            ALTER TABLE ai_agent
            RENAME COLUMN human_approval_required TO human_oversight_required
        """)

    cr.execute("""
        SELECT res_id FROM ir_model_data
        WHERE module = 'grcbit_ai' AND name = 'rule_ai_agent_company'
          AND model = 'ir.rule'
    """)
    rule_ids = [row[0] for row in cr.fetchall()]
    if rule_ids:
        cr.execute("DELETE FROM ir_rule WHERE id = ANY(%s)", (rule_ids,))
        cr.execute("""
            DELETE FROM ir_model_data
            WHERE module = 'grcbit_ai' AND name = 'rule_ai_agent_company'
              AND model = 'ir.rule'
        """)
