import json

from odoo.tools import html2plaintext
from psycopg2 import sql
from psycopg2.extras import Json


FIELDS = {
    'organizational_profile': (
        'description', 'purpose', 'scope_description', 'business_market',
        'business_compliance', 'business_geopolitical', 'business_corporate',
        'technology_context', 'environmental_context',
    ),
    'company_risk': ('risk_description', 'risk_consequence', 'existing_controls', 'treatment_plan'),
    'risk_factor': ('consequence',),
    'control_type': ('description',),
    'security_property': ('description',),
    'cybersecurity_concept': ('description',),
    'control_line': ('description',),
    'control_evidence': ('comment',),
    'security_domain': ('description',),
    'operational_capability': ('description',),
    'activity_control': ('description',),
    'control_design': ('description', 'draft_comment', 'design_comment', 'implemented_comment', 'approved_comment'),
    'common_vulnerability_exposure': ('description',),
}


def migrate(cr, version):
    for table, fields in FIELDS.items():
        cr.execute("""
            SELECT column_name, data_type FROM information_schema.columns
             WHERE table_schema = current_schema() AND table_name = %s
        """, (table,))
        columns = dict(cr.fetchall())
        for field in fields:
            if field not in columns:
                continue
            cr.execute(sql.SQL("SELECT id, {} FROM {} WHERE {} IS NOT NULL").format(
                sql.Identifier(field), sql.Identifier(table), sql.Identifier(field),
            ))
            for record_id, value in cr.fetchall():
                if columns[field] == 'jsonb':
                    if isinstance(value, str):
                        value = json.loads(value)
                    converted = Json({lang: html2plaintext(text) if text else text for lang, text in value.items()})
                else:
                    converted = html2plaintext(value)
                cr.execute(sql.SQL("UPDATE {} SET {} = %s WHERE id = %s").format(
                    sql.Identifier(table), sql.Identifier(field),
                ), (converted, record_id))
