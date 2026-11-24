def migrate(cr, version):
    cr.execute("""
        UPDATE ir_ui_menu AS menu
           SET name = menu.name || jsonb_build_object('es_ES', 'GRC4CISO', 'es_MX', 'GRC4CISO')
          FROM ir_model_data AS data
         WHERE data.module = 'grcbit_dashboard' AND data.name = 'menu_executive_dashboard'
           AND data.model = 'ir.ui.menu' AND data.res_id = menu.id
    """)
