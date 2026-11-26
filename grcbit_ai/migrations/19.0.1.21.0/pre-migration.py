def migrate(cr, version):
    cr.execute("""
        WITH RECURSIVE old_groups(id) AS (
            SELECT res_id FROM ir_model_data
            WHERE module = 'grcbit_ai' AND name = 'group_ai_admin'
              AND model = 'res.groups'
            UNION
            SELECT rel.gid FROM res_groups_implied_rel rel
            JOIN old_groups old ON old.id = rel.hid
        )
        INSERT INTO res_groups_users_rel (gid, uid)
        SELECT DISTINCT target.res_id, users.uid
        FROM old_groups old
        JOIN res_groups_users_rel users ON users.gid = old.id
        JOIN ir_model_data target ON target.module = 'grcbit_ai'
            AND target.name = 'group_ai_manager' AND target.model = 'res.groups'
        ON CONFLICT DO NOTHING
    """)
