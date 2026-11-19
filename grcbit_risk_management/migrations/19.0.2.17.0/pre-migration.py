import logging

from psycopg2 import sql

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_schema = current_schema() AND table_name = 'risk_factor'
    """)
    columns = {row[0] for row in cr.fetchall()}
    relations = {
        'it_system': 'it_inventory_id',
        'process': 'business_process_id',
        'vendor': 'third_party_id',
        'ai_system': 'ai_system_id',
    }
    relations = {kind: field for kind, field in relations.items() if field in columns}
    if 'risk_assessment_type' not in columns or not relations:
        return

    fields = list(relations.values())
    count = sql.SQL(' + ').join(
        sql.SQL('({} IS NOT NULL)::integer').format(sql.Identifier(field)) for field in fields
    )
    infer = sql.SQL(' ').join(
        sql.SQL("WHEN {} IS NOT NULL THEN {}").format(sql.Identifier(field), sql.Literal(kind))
        for kind, field in relations.items()
    )
    cr.execute(sql.SQL("""
        UPDATE risk_factor
           SET risk_assessment_type = CASE {}
               ELSE risk_assessment_type END
         WHERE risk_assessment_type IS NULL AND ({}) = 1
    """).format(infer, count))

    updates = sql.SQL(', ').join(
        sql.SQL("{} = CASE WHEN risk_assessment_type = {} THEN {} ELSE NULL END").format(
            sql.Identifier(field), sql.Literal(kind), sql.Identifier(field)
        )
        for kind, field in relations.items()
    )
    mismatches = sql.SQL(' OR ').join(
        sql.SQL("({} IS NOT NULL AND risk_assessment_type IS DISTINCT FROM {})").format(
            sql.Identifier(field), sql.Literal(kind)
        )
        for kind, field in relations.items()
    )
    cr.execute(sql.SQL("UPDATE risk_factor SET {} WHERE {}").format(updates, mismatches))
    _logger.warning(
        "Normalized assessment associations on %s risk factors; ambiguous links were removed.",
        cr.rowcount,
    )
