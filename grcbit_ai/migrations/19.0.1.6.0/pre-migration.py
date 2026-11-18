from odoo.exceptions import UserError


def migrate(cr, version):
    cr.execute("""
        SELECT id FROM ai_integration
        WHERE agent_id IS NULL
        ORDER BY id
        LIMIT 20
    """)
    integration_ids = [str(row[0]) for row in cr.fetchall()]
    if integration_ids:
        raise UserError(
            "Cannot upgrade grcbit_ai: integrations must be linked to an AI Agent before "
            "the agent field can be required. Update ai.integration records with missing "
            "agent_id values, then retry. First affected integration IDs: %s"
            % ", ".join(integration_ids)
        )

    cr.execute("DROP TABLE IF EXISTS ai_integration_business_process_rel")
    cr.execute("ALTER TABLE ai_integration DROP COLUMN IF EXISTS notes")
