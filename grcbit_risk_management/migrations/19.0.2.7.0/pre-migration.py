def migrate(cr, version):
    cr.execute("ALTER TABLE company_risk DROP COLUMN IF EXISTS legacy_residual_risk")
