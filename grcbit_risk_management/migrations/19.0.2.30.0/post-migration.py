def migrate(cr, version):
    cr.execute("""
        UPDATE control_design
           SET review_date = implementation_date,
               approved_date = approve_date
         WHERE implementation_date IS NOT NULL OR approve_date IS NOT NULL
    """)
