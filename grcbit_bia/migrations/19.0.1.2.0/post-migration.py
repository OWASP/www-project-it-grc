def migrate(cr, version):
    for lang in ("es_ES", "es_MX"):
        cr.execute(
            """
            UPDATE ir_ui_menu
               SET name = jsonb_set(name, ARRAY[%s], to_jsonb('BIA'::text))
             WHERE id = (
                 SELECT res_id FROM ir_model_data
                  WHERE module = 'grcbit_bia' AND name = 'menu_bia'
                    AND model = 'ir.ui.menu'
             )
               AND name ->> %s = 'Análisis Impacto Negocio'
            """,
            (lang, lang),
        )
