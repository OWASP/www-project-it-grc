def migrate(cr, version):
    cr.execute("""
        UPDATE ir_ui_menu AS menu
           SET name = menu.name ||
               CASE WHEN menu.name->>'es_ES' = 'Recursos IA' THEN '{"es_ES": "IA"}'::jsonb ELSE '{}'::jsonb END ||
               CASE WHEN menu.name->>'es_MX' = 'Recursos IA' THEN '{"es_MX": "IA"}'::jsonb ELSE '{}'::jsonb END
          FROM ir_model_data AS data
         WHERE data.module = 'grcbit_ai' AND data.name = 'mcp_server_menu_root'
           AND data.model = 'ir.ui.menu' AND data.res_id = menu.id
    """)
