def migrate(cr, version):
    for lang in ('es_ES', 'es_MX'):
        cr.execute("""
            UPDATE ir_model_fields AS field
               SET field_description = jsonb_set(field.field_description, ARRAY[%s], to_jsonb('Categoría de control (ISO27001)'::text))
              FROM ir_model_data AS data
             WHERE data.module = 'grcbit_iso27001'
               AND data.name = 'field_control_design__iso_control_id'
               AND data.model = 'ir.model.fields' AND data.res_id = field.id
               AND field.field_description->>%s IN ('Categoría Control', 'Control Category', 'Control Category (ISO27001)')
        """, (lang, lang))
    cr.execute("""
        UPDATE ir_model_fields AS field
           SET field_description = field.field_description || labels.translations
          FROM (SELECT jsonb_object_agg(code, label) AS translations
                  FROM grcbit_iso_control_custom_labels) AS labels
         WHERE field.model = 'control.design' AND field.name = 'iso_control_id'
           AND labels.translations IS NOT NULL
    """)
    cr.execute("DROP TABLE grcbit_iso_control_custom_labels")
