from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for xmlid in (
        "rule_ai_application_company", "rule_ai_application_business_process_company",
        "access_ai_application_business_process_user", "access_ai_application_business_process_admin",
    ):
        rule = env.ref("grcbit_ai." + xmlid, raise_if_not_found=False)
        if rule:
            rule.unlink()
    for table in ("ai_application_business_process", "ai_application_knowledge_source_rel"):
        cr.execute("SELECT to_regclass(%s)", (table,))
        if cr.fetchone()[0]:
            cr.execute('DELETE FROM "%s"' % table)
    cr.execute("SELECT to_regclass('ai_system_agent_rel')")
    if cr.fetchone()[0]:
        cr.execute("ALTER TABLE ai_system_agent_rel RENAME TO ai_system_agent_legacy")
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_name = 'ai_application' AND column_name = 'active'
    """)
    if cr.fetchone():
        cr.execute("""
            UPDATE ai_application SET status = 'retired'
             WHERE active = false AND status != 'retired'
        """)
