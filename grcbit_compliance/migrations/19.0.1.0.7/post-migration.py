def migrate(cr, version):
    cr.execute("""
        UPDATE ir_ui_menu AS menu
           SET name = menu.name ||
               CASE WHEN menu.name->>'es_ES' = 'Registros Cumplimiento' THEN '{"es_ES": "Cumplimiento"}'::jsonb ELSE '{}'::jsonb END ||
               CASE WHEN menu.name->>'es_MX' = 'Registros Cumplimiento' THEN '{"es_MX": "Cumplimiento"}'::jsonb ELSE '{}'::jsonb END
          FROM ir_model_data AS data
         WHERE data.module = 'grcbit_compliance' AND data.name = 'menu_compliance'
           AND data.model = 'ir.ui.menu' AND data.res_id = menu.id
    """)
