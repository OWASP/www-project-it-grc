def migrate(cr, version):
    cr.execute("""
        CREATE TEMP TABLE grcbit_classification_custom_labels AS
        SELECT language.code, field.field_description->>language.code AS label
          FROM ir_model_fields AS field
          CROSS JOIN (VALUES ('es_ES'), ('es_MX')) AS language(code)
         WHERE field.model = 'data.classification' AND field.name = 'name'
           AND field.field_description->>language.code IS NOT NULL
           AND field.field_description->>language.code NOT IN
               ('Clasificación Dato', 'Data Classification', 'Classification', 'Clasificación')
    """)
