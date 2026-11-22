def migrate(cr, version):
    for language in ('es_ES', 'es_MX'):
        cr.execute("""
            UPDATE ir_ui_menu AS menu
               SET name = menu.name || jsonb_build_object(%s, 'Gestión de Activos')
              FROM ir_model_data AS data
             WHERE data.module = 'grcbit_base'
               AND data.name = 'menu_asset_management'
               AND data.model = 'ir.ui.menu'
               AND data.res_id = menu.id
               AND menu.name->>%s = 'Registros Activos'
        """, (language, language))
