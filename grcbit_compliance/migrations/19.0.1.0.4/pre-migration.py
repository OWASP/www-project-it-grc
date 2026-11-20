from psycopg2 import sql


OLD_XMLIDS = (
    'menu_compliance_iso_control',
    'compliance_iso_control_view',
    'compliance_iso_control_form',
    'compliance_iso_control_kanban',
    'compliance_iso_control_search',
    'compliance_iso_control_action',
)


def _delete_xml_records(cr, model, names):
    cr.execute("""
        SELECT res_id FROM ir_model_data
         WHERE module = 'grcbit_compliance' AND model = %s AND name = ANY(%s)
    """, (model, list(names)))
    record_ids = [row[0] for row in cr.fetchall()]
    if record_ids:
        table = {
            'ir.ui.menu': 'ir_ui_menu',
            'ir.ui.view': 'ir_ui_view',
            'ir.actions.act_window': 'ir_actions',
        }[model]
        cr.execute(sql.SQL('DELETE FROM {} WHERE id = ANY(%s)').format(
            sql.Identifier(table),
        ), (record_ids,))
    cr.execute("""
        DELETE FROM ir_model_data
         WHERE module = 'grcbit_compliance' AND model = %s AND name = ANY(%s)
    """, (model, list(names)))


def _delete_by_model(cr, table, column, model_ids):
    if not model_ids:
        return
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_schema = current_schema()
           AND table_name = %s AND column_name = %s
    """, (table, column))
    if cr.fetchone():
        cr.execute(sql.SQL('DELETE FROM {} WHERE {} = ANY(%s)').format(
            sql.Identifier(table), sql.Identifier(column),
        ), (model_ids,))


def migrate(cr, version):
    _delete_xml_records(cr, 'ir.ui.menu', OLD_XMLIDS[:1])
    _delete_xml_records(cr, 'ir.actions.act_window', OLD_XMLIDS[-1:])
    _delete_xml_records(cr, 'ir.ui.view', OLD_XMLIDS[1:-1])

    cr.execute("""
        SELECT id FROM ir_model WHERE model = 'compliance.iso.control'
    """)
    model_ids = [row[0] for row in cr.fetchall()]
    if model_ids:
        cr.execute("""
            SELECT relation_table
              FROM ir_model_fields
             WHERE model = 'compliance.iso.control'
               AND ttype = 'many2many'
               AND relation_table IS NOT NULL
        """)
        relation_tables = [row[0] for row in cr.fetchall()]

        for table, column in (
            ('ir_model_access', 'model_id'),
            ('ir_model_constraint', 'model'),
            ('ir_model_relation', 'model'),
            ('ir_model_inherit', 'model_id'),
            ('ir_model_inherit', 'parent_id'),
            ('ir_model_spreadsheet_dashboard_rel', 'ir_model_id'),
            ('ir_rule', 'model_id'),
            ('mail_activity', 'res_model_id'),
            ('mail_activity_plan', 'res_model_id'),
            ('mail_activity_schedule', 'res_model_id'),
            ('mail_template', 'model_id'),
            ('mail_alias', 'alias_model_id'),
            ('mail_alias', 'alias_parent_model_id'),
            ('fetchmail_server', 'object_id'),
            ('base_language_export', 'model_id'),
            ('ir_act_server', 'model_id'),
            ('ir_act_server', 'crud_model_id'),
            ('ir_act_server', 'update_related_model_id'),
            ('ir_act_report_xml', 'binding_model_id'),
            ('ir_act_client', 'binding_model_id'),
            ('ir_act_window', 'binding_model_id'),
            ('ir_actions', 'binding_model_id'),
        ):
            _delete_by_model(cr, table, column, model_ids)

        for table, column in (
            ('ir_act_report_xml', 'model'),
            ('mail_template', 'model'),
        ):
            cr.execute(sql.SQL('DELETE FROM {} WHERE {} = %s').format(
                sql.Identifier(table), sql.Identifier(column),
            ), ('compliance.iso.control',))

        cr.execute("""
            DELETE FROM ir_model_inherit
             WHERE model_id = ANY(%s) OR parent_id = ANY(%s)
        """, (model_ids, model_ids))
        cr.execute('DELETE FROM ir_model_fields WHERE model_id = ANY(%s)', (model_ids,))
        cr.execute('DELETE FROM ir_model WHERE id = ANY(%s)', (model_ids,))

        for relation_table in relation_tables:
            cr.execute(sql.SQL('DROP TABLE IF EXISTS {}').format(sql.Identifier(relation_table)))

    cr.execute("""
        DELETE FROM ir_model_data
         WHERE module = 'grcbit_compliance'
           AND (
               left(name, length('access_compliance_iso_control_')) = 'access_compliance_iso_control_'
               OR name = 'model_compliance_iso_control'
               OR left(name, length('field_compliance_iso_control__')) = 'field_compliance_iso_control__'
           )
    """)

    for table, field in (
        ('mail_message', 'model'),
        ('mail_followers', 'res_model'),
        ('mail_activity', 'res_model'),
        ('ir_attachment', 'res_model'),
    ):
        cr.execute("""
            SELECT 1 FROM information_schema.columns
             WHERE table_schema = current_schema()
               AND table_name = %s AND column_name = %s
        """, (table, field))
        if cr.fetchone():
            cr.execute(
                sql.SQL('DELETE FROM {} WHERE {} = %s').format(
                    sql.Identifier(table), sql.Identifier(field),
                ),
                ('compliance.iso.control',),
            )

    cr.execute("""
        SELECT 1 FROM information_schema.tables
         WHERE table_schema = current_schema()
           AND table_name = 'compliance_iso_control'
    """)
    if cr.fetchone():
        cr.execute('DROP TABLE compliance_iso_control CASCADE')
