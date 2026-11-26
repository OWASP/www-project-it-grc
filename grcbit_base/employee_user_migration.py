import logging

from psycopg2 import sql

_logger = logging.getLogger(__name__)


def clear_employee_references(cr, fields, relations=()):
    for table, column in fields:
        cr.execute("""
            SELECT 1 FROM information_schema.columns
             WHERE table_schema = current_schema() AND table_name = %s AND column_name = %s
        """, (table, column))
        if not cr.fetchone():
            continue
        cr.execute("""
            SELECT c.conname FROM pg_constraint c
            JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey)
            WHERE c.conrelid = %s::regclass AND c.contype = 'f' AND a.attname = %s
        """, (table, column))
        for (constraint,) in cr.fetchall():
            cr.execute(sql.SQL("ALTER TABLE {} DROP CONSTRAINT {}").format(
                sql.Identifier(table), sql.Identifier(constraint),
            ))
        cr.execute(sql.SQL("ALTER TABLE {} ALTER COLUMN {} DROP NOT NULL").format(
            sql.Identifier(table), sql.Identifier(column),
        ))
        cr.execute(sql.SQL("UPDATE {} SET {} = NULL WHERE {} IS NOT NULL").format(
            sql.Identifier(table), sql.Identifier(column), sql.Identifier(column),
        ))
        if cr.rowcount:
            _logger.warning("Cleared %s employee references in %s.%s for manual reassignment",
                            cr.rowcount, table, column)
    for table in relations:
        cr.execute("SELECT to_regclass(%s)", (table,))
        if not cr.fetchone()[0]:
            continue
        cr.execute(sql.SQL("DELETE FROM {}").format(sql.Identifier(table)))
        _logger.warning("Cleared %s employee relations in %s for manual reassignment", cr.rowcount, table)
        cr.execute("""
            SELECT c.conname FROM pg_constraint c
            JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey)
            WHERE c.conrelid = %s::regclass AND c.contype = 'f' AND a.attname = 'employee_id'
        """, (table,))
        for (constraint,) in cr.fetchall():
            cr.execute(sql.SQL("ALTER TABLE {} DROP CONSTRAINT {}").format(
                sql.Identifier(table), sql.Identifier(constraint),
            ))
