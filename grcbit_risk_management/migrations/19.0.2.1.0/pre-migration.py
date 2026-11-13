LEVELS = {
    'impact': ('Insignificant', 'Minor', 'Moderate', 'Major', 'Catastrophic'),
    'probability': ('Rare', 'Unlikely', 'Possible', 'Likely', 'Almost Certain'),
    'risk': ('Low', 'Medium', 'Moderate', 'High', 'Critical'),
}


def _bind_xmlid(cr, name, model, record_id):
    cr.execute("""
        INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
        VALUES ('grcbit_risk_management', %s, %s, %s, false)
        ON CONFLICT (module, name)
        DO UPDATE SET model = EXCLUDED.model, res_id = EXCLUDED.res_id, noupdate = false
    """, (name, model, record_id))


def migrate(cr, version):
    cr.execute("""
        UPDATE ir_model_data
           SET noupdate = true
         WHERE module = 'grcbit_risk_management'
           AND model IN ('impact.level', 'probability.level', 'risk.level', 'inherent.risk.level')
    """)
    cr.execute("SELECT id, name, value FROM risk_level WHERE value BETWEEN 1 AND 5")
    for _, old_name, value in cr.fetchall():
        new_name = LEVELS['risk'][value - 1]
        for field in ('inherent_risk', 'residual_risk'):
            cr.execute(
                f"UPDATE risk_factor SET {field} = %s WHERE {field} = %s",
                (f'__grcbit_risk_value_{value}__', old_name),
            )
    for value, name in enumerate(LEVELS['risk'], 1):
        cr.execute("""
            UPDATE risk_factor
               SET inherent_risk = CASE WHEN inherent_risk = %s THEN %s ELSE inherent_risk END,
                   residual_risk = CASE WHEN residual_risk = %s THEN %s ELSE residual_risk END
        """, (f'__grcbit_risk_value_{value}__', name, f'__grcbit_risk_value_{value}__', name))

    level_ids = {}
    for kind, names in LEVELS.items():
        table = f'{kind}_level'
        model = f'{kind}.level'
        cr.execute(f"SELECT id, value FROM {table} WHERE value BETWEEN 1 AND 5")
        level_ids[kind] = dict((value, record_id) for record_id, value in cr.fetchall())
        cr.execute(
            f"UPDATE {table} SET name = name || ' (archived ' || id || ')' "
            "WHERE value NOT BETWEEN 1 AND 5 AND name = ANY(%s)",
            (list(names),),
        )
        cr.execute(f"UPDATE {table} SET name = '__grcbit_migration_' || id WHERE value BETWEEN 1 AND 5")
        cr.execute(f"UPDATE {table} SET active = false WHERE value NOT BETWEEN 1 AND 5")
        cr.execute("""
            SELECT 1 FROM information_schema.columns
             WHERE table_schema = current_schema() AND table_name = %s AND column_name = 'matrix_size'
        """, (table,))
        if cr.fetchone():
            cr.execute(f"ALTER TABLE {table} ALTER COLUMN matrix_size DROP NOT NULL")
        for value, record_id in level_ids[kind].items():
            _bind_xmlid(cr, f'{kind}_level_{value}', model, record_id)

    cr.execute("""
        SELECT id, probability_level_id, impact_level_id
          FROM inherent_risk_level ORDER BY active DESC NULLS LAST, id
    """)
    combinations = {}
    for record_id, probability_id, impact_id in cr.fetchall():
        combinations.setdefault((probability_id, impact_id), record_id)
    cr.execute("UPDATE inherent_risk_level SET active = false")
    for probability, probability_id in level_ids['probability'].items():
        for impact, impact_id in level_ids['impact'].items():
            record_id = combinations.get((probability_id, impact_id))
            if record_id:
                _bind_xmlid(
                    cr, f'inherent_risk_level_{probability}_{impact}',
                    'inherent.risk.level', record_id,
                )
