def migrate(cr, version):
    cr.execute(
        "SELECT model, name FROM ir_model_fields WHERE relation = %s AND model != %s",
        ("impact.category", "impact.category"),
    )
    relations = cr.fetchall()
    if relations:
        raise ValueError(
            "Cannot remove impact.category while installed models reference it: "
            + ", ".join(f"{model}.{name}" for model, name in relations)
        )
    cr.execute("SELECT to_regclass('impact_category'), to_regclass('impact_category_legacy')")
    source, backup = cr.fetchone()
    if source and backup:
        raise ValueError("impact_category_legacy already exists; preserve it before upgrading.")
    if source:
        cr.execute("CREATE TABLE impact_category_legacy AS TABLE impact_category")
