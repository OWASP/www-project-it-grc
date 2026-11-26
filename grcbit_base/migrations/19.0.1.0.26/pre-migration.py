def migrate(cr, version):
    cr.execute("""
        WITH RECURSIVE old_groups(id) AS (
            SELECT res_id FROM ir_model_data
            WHERE module = 'grcbit_base' AND name = 'group_dashboard_viewer'
              AND model = 'res.groups'
            UNION
            SELECT rel.gid FROM res_groups_implied_rel rel
            JOIN old_groups old ON old.id = rel.hid
        )
        INSERT INTO res_groups_users_rel (gid, uid)
        SELECT DISTINCT target.res_id, users.uid
        FROM old_groups old
        JOIN res_groups_users_rel users ON users.gid = old.id
        JOIN ir_model_data target ON target.module = 'grcbit_base'
            AND target.name = 'group_grc_auditor' AND target.model = 'res.groups'
        ON CONFLICT DO NOTHING
    """)
