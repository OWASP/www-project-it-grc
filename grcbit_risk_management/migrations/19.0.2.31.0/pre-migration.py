def migrate(cr, version):
    cr.execute("""
        UPDATE control_design
           SET state = CASE state WHEN 'draft' THEN 'design' WHEN 'designed' THEN 'in_progress' END
         WHERE state IN ('draft', 'designed')
    """)
