def migrate(cr, version):
    cr.execute("""
        UPDATE ir_ui_menu AS menu
           SET name = menu.name ||
               CASE WHEN menu.name->>'es_ES' = 'Módulos SGSI' THEN '{"es_ES": "ISMS"}'::jsonb ELSE '{}'::jsonb END ||
               CASE WHEN menu.name->>'es_MX' = 'Módulos SGSI' THEN '{"es_MX": "ISMS"}'::jsonb ELSE '{}'::jsonb END
          FROM ir_model_data AS data
         WHERE data.module = 'grcbit_iso27001' AND data.name = 'menu_control_attribute'
           AND data.model = 'ir.ui.menu' AND data.res_id = menu.id
    """)
