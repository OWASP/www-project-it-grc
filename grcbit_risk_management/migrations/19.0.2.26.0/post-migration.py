import io
from pathlib import Path

import polib

from odoo.modules.module import get_module_path
from odoo.tools.translate import TranslationImporter


def migrate(cr, version):
    categories = (
        ('governance', 'Gobierno y organización', 'Governance and Organization'),
        ('market', 'Mercado y clientes', 'Market and Customers'),
        ('legal', 'Legal / regulatorio / contractual', 'Legal / Regulatory / Contractual'),
        ('technology', 'Tecnología y amenazas', 'Technology and Threats'),
        ('people', 'Personas y cultura', 'People and Culture'),
        ('environment', 'Ambiente / cambio climático', 'Environment / Climate Change'),
        ('economic', 'Económico / geopolítico', 'Economic / Geopolitical'),
        ('other', 'Otro', 'Other'),
    )
    for key, old, new in categories:
        cr.execute("""
            UPDATE organizational_issue_category AS category
               SET name = category.name || jsonb_build_object('en_US', %s)
                   || jsonb_build_object(
                       'es_ES', COALESCE(category.name->>'es_ES', %s),
                       'es_MX', COALESCE(category.name->>'es_MX', %s))
              FROM ir_model_data AS data
             WHERE data.module = 'grcbit_risk_management' AND data.name = %s
               AND data.model = 'organizational.issue.category' AND data.res_id = category.id
               AND category.name->>'en_US' = %s
        """, (new, old, old, 'issue_category_' + key, old))

    cr.execute("SELECT code FROM res_lang WHERE active AND code IN ('es_ES', 'es_MX')")
    importer = TranslationImporter(cr, verbose=False)
    for (lang,) in cr.fetchall():
        filename = 'es.po' if lang == 'es_ES' else 'es_MX.po'
        path = Path(get_module_path('grcbit_risk_management')) / 'i18n' / filename
        catalog = polib.pofile(str(path))
        catalog[:] = [entry for entry in catalog
                      if (entry.msgctxt or '').startswith('org-context-')
                      and not (entry.msgctxt or '').startswith(('org-context-category-', 'org-context-error-'))]
        content = io.BytesIO(str(catalog).encode())
        content.name = filename
        importer.load(content, 'po', lang)
    importer.save(overwrite=True)
