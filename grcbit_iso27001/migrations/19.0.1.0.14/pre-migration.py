def migrate(cr, version):
    cr.execute("""
        SELECT 1
          FROM pg_attribute
         WHERE attrelid = to_regclass('isms_raci')
           AND attname = 'responsible'
           AND atttypid = 'integer'::regtype
           AND NOT attisdropped
    """)
    if not cr.fetchone():
        return

    cr.execute("ALTER TABLE isms_raci RENAME COLUMN responsible TO responsible_employee_id")
    cr.execute("ALTER TABLE isms_raci ADD COLUMN responsible varchar")
    cr.execute("""
        UPDATE isms_raci AS raci
           SET responsible = employee.name
          FROM hr_employee AS employee
         WHERE employee.id = raci.responsible_employee_id
    """)
    cr.execute("ALTER TABLE isms_raci DROP COLUMN responsible_employee_id")
