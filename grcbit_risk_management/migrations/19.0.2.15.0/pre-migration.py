def migrate(cr, version):
    cr.execute("SELECT to_regclass('risk_factor_vulnerability_management')")
    if not cr.fetchone()[0]:
        return

    cr.execute("""
        CREATE TABLE grcbit_rm_215_risk_cve_links (
            risk_factor_id integer NOT NULL,
            vulnerability_id integer NOT NULL,
            PRIMARY KEY (risk_factor_id, vulnerability_id)
        )
    """)
    cr.execute("""
        INSERT INTO grcbit_rm_215_risk_cve_links (risk_factor_id, vulnerability_id)
        SELECT DISTINCT risk_factor_id, cve_id
        FROM risk_factor_vulnerability_management
        WHERE risk_factor_id IS NOT NULL AND cve_id IS NOT NULL
        ON CONFLICT DO NOTHING
    """)
