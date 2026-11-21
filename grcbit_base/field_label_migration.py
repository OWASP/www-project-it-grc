from pathlib import Path

import polib
from psycopg2.extras import execute_values

from odoo.modules.module import get_module_path
from odoo.tools.translate import TranslationImporter


def migrate_field_labels(cr, module):
    cr.execute("SELECT code FROM res_lang WHERE active AND code IN ('es_ES', 'es_MX')")
    importer = TranslationImporter(cr, verbose=False)
    for (lang,) in cr.fetchall():
        filename = 'es.po' if lang == 'es_ES' else 'es_MX.po'
        path = Path(get_module_path(module)) / 'i18n' / filename
        if not path.exists():
            continue
        prefix = f'model:ir.model.fields,field_description:{module}.'
        view_prefix = f'model_terms:ir.ui.view,arch_db:{module}.'
        values = []
        for entry in polib.pofile(str(path)):
            if not entry.msgstr:
                continue
            for occurrence, _line in entry.occurrences:
                if (entry.msgctxt or '').startswith('field-label-') and occurrence.startswith(prefix):
                    values.append((occurrence[len(prefix):], entry.msgstr))
                elif (entry.msgctxt or '').startswith('field-view-label-') and occurrence.startswith(view_prefix):
                    view = module + '.' + occurrence[len(view_prefix):]
                    importer.model_terms_translations['ir.ui.view']['arch_db'][view][entry.msgid][lang] = entry.msgstr
        if values:
            query = cr.mogrify("""
                UPDATE ir_model_fields AS field
                   SET field_description = jsonb_set(field.field_description, ARRAY[%s], to_jsonb(labels.label::text))
                  FROM ir_model_data AS data, (VALUES %%s) AS labels(xmlid, label)
                 WHERE data.module = %s AND data.model = 'ir.model.fields'
                   AND data.name = labels.xmlid AND field.id = data.res_id
                   AND field.field_description IS NOT NULL
            """, (lang, module))
            execute_values(cr, query, values, page_size=1000)
    importer.save(overwrite=True)
