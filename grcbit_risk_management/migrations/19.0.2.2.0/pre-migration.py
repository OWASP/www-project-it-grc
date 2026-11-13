CRITERIA = {
    'control_design_criteria': (
        'control.design.criteria',
        'control_design_criteria_',
        'control_design_criteria_id',
    ),
    'control_evaluation_criteria': (
        'control.evaluation.criteria',
        'control_evaluation_criteria_',
        'control_evaluation_criteria_id',
    ),
}

NAME_LEVELS = {
    'ineffective': 1,
    'weak': 2,
    'less effective': 2,
    'adequate': 3,
    'effective': 4,
    'strong': 4,
    'optimal': 5,
}


def _bind_xmlid(cr, name, model, record_id):
    cr.execute("""
        INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
        VALUES ('grcbit_risk_management', %s, %s, %s, false)
        ON CONFLICT (module, name)
        DO UPDATE SET model = EXCLUDED.model, res_id = EXCLUDED.res_id, noupdate = false
    """, (name, model, record_id))


def _level_for_name(name):
    return NAME_LEVELS.get((name or '').strip().lower())


def _residual_level(inherent, effectiveness):
    return {
        5: {1: 5, 2: 5, 3: 4, 4: 3, 5: 2},
        4: {1: 4, 2: 4, 3: 3, 4: 2, 5: 1},
        3: {1: 3, 2: 3, 3: 2, 4: 1, 5: 1},
        2: {1: 2, 2: 2, 3: 1, 4: 1, 5: 1},
        1: {1: 1, 2: 1, 3: 1, 4: 1, 5: 1},
    }[inherent][effectiveness]


def migrate(cr, version):
    cr.execute("""
        UPDATE ir_model_data
           SET noupdate = false
         WHERE module = 'grcbit_risk_management'
           AND model IN (
               'control.design.criteria', 'control.evaluation.criteria',
               'residual.risk.level'
           )
    """)

    for table, (model, xmlid_prefix, control_field) in CRITERIA.items():
        cr.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS level INTEGER")
        cr.execute(f"SELECT id, name, active FROM {table} ORDER BY active DESC, id")
        records = cr.fetchall()
        assigned = set()
        keeper_by_level = {}
        for record_id, name, active in records:
            level = _level_for_name(name)
            if level is None:
                continue
            if level in assigned:
                cr.execute(
                    f"UPDATE {table} SET level = -id, active = false, "
                    "name = name || ' (archived ' || id || ')' WHERE id = %s",
                    (record_id,),
                )
                cr.execute(
                    f"UPDATE control_design SET {control_field} = %s WHERE {control_field} = %s",
                    (keeper_by_level[level], record_id),
                )
                continue
            assigned.add(level)
            keeper_by_level[level] = record_id
            cr.execute(f"UPDATE {table} SET level = %s, active = true WHERE id = %s", (level, record_id))
            _bind_xmlid(cr, f'{xmlid_prefix}{level}', model, record_id)

        for record_id, name, active in records:
            if _level_for_name(name) is None:
                cr.execute(
                    f"UPDATE {table} SET level = -id, active = false, name = name || ' (archived ' || id || ')' WHERE id = %s",
                    (record_id,),
                )
                cr.execute(
                    f"UPDATE control_design SET {control_field} = NULL WHERE {control_field} = %s",
                    (record_id,),
                )

    cr.execute("""
        SELECT id, name, value
          FROM risk_level
         WHERE value BETWEEN 1 AND 5
    """)
    risk_ids = {value: record_id for record_id, name, value in cr.fetchall()}

    cr.execute("UPDATE residual_risk_level SET active = false")
    cr.execute("""
        SELECT residual.id, inherent.value, evaluation.level, residual.active
          FROM residual_risk_level AS residual
          JOIN risk_level AS inherent ON inherent.id = residual.inherent_risk_level_id
          JOIN control_evaluation_criteria AS evaluation
            ON evaluation.id = residual.control_evaluation_criteria_id
         ORDER BY residual.active DESC, residual.id
    """)
    seen = set()
    for record_id, inherent, effectiveness, active in cr.fetchall():
        if inherent not in risk_ids or effectiveness not in range(1, 6):
            continue
        pair = (inherent, effectiveness)
        if pair in seen:
            continue
        seen.add(pair)
        residual_value = _residual_level(inherent, effectiveness)
        cr.execute("""
            UPDATE residual_risk_level
               SET active = true, residual_risk_level_id = %s
             WHERE id = %s
        """, (risk_ids[residual_value], record_id))
        _bind_xmlid(
            cr, f'residual_risk_{inherent}_{effectiveness}',
            'residual.risk.level', record_id,
        )
