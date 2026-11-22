from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    view = env.ref('grcbit_base.data_inventory_form')
    replacements = {
        'Business Process': ('Proceso de negocio', 'Proceso Negocio'),
        'IT Asset': ('Activo de TI', 'Activo TI'),
        'Physical Locations': ('', 'Ubicaciones Físicas'),
        'Open Business Process': ('', 'Abrir Proceso Negocio'),
        'Open IT System': ('', 'Abrir Sistema TI'),
        'Open Vendor': ('', 'Abrir Proveedor'),
    }
    active_languages = {code for code, _ in env['res.lang'].get_installed()}
    for lang in ('es_ES', 'es_MX'):
        cr.execute("""
            UPDATE ir_ui_menu AS menu
               SET name = menu.name || jsonb_build_object(%s, 'Gestión Activos')
              FROM ir_model_data AS data
             WHERE data.module = 'grcbit_base'
               AND data.name = 'menu_asset_management'
               AND data.model = 'ir.ui.menu'
               AND data.res_id = menu.id
               AND menu.name->>%s = 'Gestión de Activos'
        """, (lang, lang))
        if lang not in active_languages:
            continue
        terms, _ = view.get_field_translations('arch_db', [lang])
        updates = {
            term['source']: replacements[term['source']][1]
            for term in terms
            if term['source'] in replacements
            and term['value'] == replacements[term['source']][0]
        }
        if updates:
            view.update_field_translations('arch_db', {lang: updates})
