def migrate(cr, version):
    cr.execute("""
        SELECT DISTINCT periodicity FROM isms_kpi
         WHERE periodicity IS NOT NULL AND btrim(periodicity) <> ''
           AND lower(btrim(periodicity)) NOT IN
               ('monthly', 'bi-monthly', 'quarterly', 'tri-annual', 'semi-annual', 'annual')
    """)
    invalid = [row[0] for row in cr.fetchall()]
    if invalid:
        raise ValueError(
            "Cannot migrate ISMS KPI periodicities. Replace unsupported values before upgrading: %s"
            % ', '.join(invalid)
        )
    cr.execute("""
        UPDATE isms_kpi SET periodicity = CASE lower(btrim(periodicity))
            WHEN 'monthly' THEN 'Monthly'
            WHEN 'bi-monthly' THEN 'Bi-monthly'
            WHEN 'quarterly' THEN 'Quarterly'
            WHEN 'tri-annual' THEN 'Tri-annual'
            WHEN 'semi-annual' THEN 'Semi-annual'
            WHEN 'annual' THEN 'Annual'
            ELSE NULL END
        WHERE periodicity IS NOT NULL
    """)
