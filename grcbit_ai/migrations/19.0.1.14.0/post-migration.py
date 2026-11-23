from odoo.addons.grcbit_base.field_label_migration import migrate_field_labels


def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_system_application_legacy')")
    if cr.fetchone()[0]:
        cr.execute("""
            INSERT INTO ai_system_application
                (system_id, application_id, create_uid, create_date, write_uid, write_date)
            SELECT rel.system_id, rel.application_id, 1, NOW(), 1, NOW()
              FROM ai_system_application_legacy AS rel
              JOIN ai_system AS system ON system.id = rel.system_id
              JOIN ai_application AS application ON application.id = rel.application_id
            ON CONFLICT (system_id, application_id) DO NOTHING
        """)
        cr.execute("DROP TABLE ai_system_application_legacy")
    migrate_field_labels(cr, "grcbit_ai")
