from odoo.tools import plaintext2html


def migrate(cr, version):
    columns = (
        "description", "business_market", "business_compliance",
        "business_geopolitical", "business_corporate",
    )
    cr.execute("SELECT id, " + ", ".join(columns) + " FROM organizational_profile")
    for row in cr.fetchall():
        values = [plaintext2html(value) if value else value for value in row[1:]]
        cr.execute(
            "UPDATE organizational_profile SET "
            + ", ".join(column + " = %s" for column in columns)
            + " WHERE id = %s",
            (*values, row[0]),
        )
