from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    integration_rule = env.ref(
        "grcbit_ai.rule_ai_integration_company", raise_if_not_found=False,
    )
    if integration_rule:
        integration_rule.unlink()

    cr.execute("SELECT to_regclass('ai_agent_llm_model_rel')")
    if cr.fetchone()[0]:
        cr.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = 'ai_agent' AND column_name = 'llm_model_description'
        """)
        has_legacy_description = bool(cr.fetchone())
        description = (
            "COALESCE(agent.llm_model_description, '')"
            if has_legacy_description else "''"
        )
        cr.execute(f"""
            INSERT INTO ai_agent_llm_model (
                agent_id, llm_model_id, description,
                create_uid, create_date, write_uid, write_date
            )
            SELECT rel.agent_id, rel.llm_model_id, {description},
                   1, NOW(), 1, NOW()
            FROM ai_agent_llm_model_rel rel
            LEFT JOIN ai_agent agent ON agent.id = rel.agent_id
            ON CONFLICT (agent_id, llm_model_id) DO NOTHING
        """)
        cr.execute("DROP TABLE ai_agent_llm_model_rel")
    cr.execute("ALTER TABLE ai_agent DROP COLUMN IF EXISTS llm_model_description")
