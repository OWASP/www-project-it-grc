from odoo.exceptions import UserError


def migrate(cr, version):
    duplicate_checks = (
        ("ai_host", ("name", "environment", "company_id")),
        ("ai_host_mcp_connection", ("ai_host_id", "mcp_server_id")),
        ("mcp_security_rule", ("code",)),
    )
    duplicates = []
    for table, columns in duplicate_checks:
        group_by = ", ".join(columns)
        not_null = " AND ".join(f"{column} IS NOT NULL" for column in columns)
        cr.execute(
            f"SELECT array_agg(id ORDER BY id) FROM {table} "
            f"WHERE {not_null} GROUP BY {group_by} HAVING count(*) > 1 LIMIT 10"
        )
        for (ids,) in cr.fetchall():
            duplicates.append(f"{table} ({group_by}): {', '.join(map(str, ids))}")
    if duplicates:
        raise UserError(
            "Cannot enable AI uniqueness constraints because duplicate records exist. "
            "Resolve the duplicates without losing needed references, then retry the upgrade. "
            "The following are up to 10 duplicate groups per model (record IDs):\n"
            + "\n".join(duplicates)
        )
