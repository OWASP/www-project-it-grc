def migrate(cr, version):
    for table, xmlid, old_name in (
        ('ir_ui_menu', 'menu_risk_factor', 'Factor de riesgo de TI'),
        ('ir_act_window', 'risk_factor_action', 'Factor Riesgo'),
    ):
        for lang in ('es_ES', 'es_MX'):
            cr.execute(
                f"""
                UPDATE {table}
                   SET name = jsonb_set(name, ARRAY[%s], to_jsonb(%s::text))
                 WHERE id = (
                     SELECT res_id FROM ir_model_data
                      WHERE module = 'grcbit_risk_management' AND name = %s
                 )
                   AND name ->> %s = %s
                """,
                (lang, 'Registro de riesgos', xmlid, lang, old_name),
            )
