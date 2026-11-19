from html import escape

from odoo.tools import html_sanitize


def migrate(cr, version):
    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'common_vulnerability_exposure'
    """)
    if 'description' not in {row[0] for row in cr.fetchall()}:
        return

    cr.execute("""
        SELECT id, description FROM common_vulnerability_exposure
        WHERE description IS NOT NULL AND description != ''
    """)
    for record_id, description in cr.fetchall():
        if '<' in description and '>' in description:
            formatted = html_sanitize(description)
        else:
            formatted = ''.join(
                '<p>%s</p>' % escape(line)
                for line in description.splitlines() if line.strip()
            )
        if not formatted:
            formatted = '<p>%s</p>' % escape(description)
        cr.execute("""
            UPDATE common_vulnerability_exposure
               SET description = %s
             WHERE id = %s
        """, (formatted, record_id))
