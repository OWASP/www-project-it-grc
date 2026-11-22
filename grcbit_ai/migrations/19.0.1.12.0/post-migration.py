from odoo.addons.grcbit_base.field_label_migration import migrate_field_labels


def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_system_agent_legacy')")
    if cr.fetchone()[0]:
        cr.execute("""
            INSERT INTO ai_system_agent
                (system_id, ai_agent_id, create_uid, create_date, write_uid, write_date)
            SELECT rel.system_id, rel.agent_id, 1, NOW(), 1, NOW()
              FROM ai_system_agent_legacy AS rel
              JOIN ai_system AS system ON system.id = rel.system_id
              JOIN ai_agent AS agent ON agent.id = rel.agent_id
            ON CONFLICT (system_id, ai_agent_id) DO NOTHING
        """)
        cr.execute("DROP TABLE ai_system_agent_legacy")
    migrate_field_labels(cr, 'grcbit_ai')
