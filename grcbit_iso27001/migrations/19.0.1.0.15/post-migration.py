def migrate(cr, version):
    # Category and legacy statement links do not establish new ISO assignments.
    cr.execute("""
        UPDATE statement_applicability
           SET control_status = 0,
               control_coverage_percentage = 0,
               iso_control_design = 0,
               iso_control_effectiveness = 0
    """)
