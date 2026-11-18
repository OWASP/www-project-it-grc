def migrate(cr, version):
    cr.execute("""
        CREATE TABLE grcbit_rm_216_active_cve_view (view_id integer PRIMARY KEY)
    """)
    cr.execute("""
        INSERT INTO grcbit_rm_216_active_cve_view (view_id)
        SELECT v.id
          FROM ir_ui_view v
          JOIN ir_model_data data ON data.res_id = v.id
         WHERE data.module = 'grcbit_risk_management'
           AND data.name = 'cve_formview_inh'
           AND data.model = 'ir.ui.view'
           AND v.active
    """)
    cr.execute("""
        UPDATE ir_ui_view
           SET active = false
         WHERE id IN (
             SELECT data.res_id
               FROM ir_model_data data
              WHERE data.module = 'grcbit_risk_management'
                AND data.name IN ('cve_formview_inh', 'cve_list_cvss_calculator_button')
                AND data.model = 'ir.ui.view'
         )
    """)
