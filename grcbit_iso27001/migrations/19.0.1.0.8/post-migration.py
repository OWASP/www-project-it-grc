from psycopg2 import sql


def migrate(cr, version):
    for table in (
        'control_type', 'security_property', 'cybersecurity_concept',
        'operational_capability', 'security_domain',
    ):
        cr.execute(sql.SQL("UPDATE {} SET color = floor(random() * 11)::integer + 1").format(
            sql.Identifier(table),
        ))
