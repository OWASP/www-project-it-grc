from odoo.addons.grcbit_base.field_label_migration import migrate_field_labels


def migrate(cr, version):
    migrate_field_labels(cr, 'grcbit_base')
    cr.execute("""
        UPDATE ir_ui_menu AS menu
           SET name = menu.name || jsonb_build_object('es_ES', 'Componentes TI', 'es_MX', 'Componentes TI')
          FROM ir_model_data AS data
         WHERE data.module = 'grcbit_base' AND data.name = 'menu_it_components'
           AND data.model = 'ir.ui.menu' AND data.res_id = menu.id
    """)
