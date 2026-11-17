def migrate(cr, version):
    cr.execute("""
        UPDATE risk_factor
           SET risk_assessment_type = 'it_system'
         WHERE risk_assessment_type = 'it'
    """)
