def migrate(cr, version):
    cr.execute("""
        CREATE TEMP TABLE grcbit_iso_control_custom_labels AS
        SELECT language.code, field.field_description->>language.code AS label
          FROM ir_model_fields AS field
          CROSS JOIN (VALUES ('es_ES'), ('es_MX')) AS language(code)
         WHERE field.model = 'control.design' AND field.name = 'iso_control_id'
           AND field.field_description->>language.code IS NOT NULL
           AND field.field_description->>language.code NOT IN
               ('Categoría Control', 'Control Category', 'Control Category (ISO27001)', 'Categoría de control (ISO27001)')
    """)
