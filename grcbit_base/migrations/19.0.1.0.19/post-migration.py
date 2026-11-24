def migrate(cr, version):
    for lang in ('es_ES', 'es_MX'):
        cr.execute("""
            UPDATE ir_model_fields AS field
               SET field_description = jsonb_set(field.field_description, ARRAY[%s], to_jsonb('Clasificación'::text))
              FROM ir_model_data AS data
             WHERE data.module = 'grcbit_base'
               AND data.name = 'field_data_classification__name'
               AND data.model = 'ir.model.fields' AND data.res_id = field.id
               AND field.field_description->>%s IN ('Clasificación Dato', 'Data Classification', 'Classification')
        """, (lang, lang))
    cr.execute("""
        UPDATE ir_model_fields AS field
           SET field_description = field.field_description || labels.translations
          FROM (SELECT jsonb_object_agg(code, label) AS translations
                  FROM grcbit_classification_custom_labels) AS labels
         WHERE field.model = 'data.classification' AND field.name = 'name'
           AND labels.translations IS NOT NULL
    """)
    cr.execute("DROP TABLE grcbit_classification_custom_labels")
