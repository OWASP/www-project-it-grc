# Risk management consolidation

`grcbit_risk_management` includes CVSS, threat scenarios and vulnerability management.
Install the Python dependencies declared in its manifest (`cvss`, `json2table` and
`requests`) in the Odoo environment before installing or upgrading the module.

Risk management catalog actions open in list view and offer list and form views.
Many-to-many selectors link existing records without creating records from the selector.
Attachment uploads and form-only configuration wizards are unaffected.

The risk framework uses five impact and probability levels and a 5x5 inherent
risk matrix. Risk scores are impact multiplied by probability; their configured
categories are Low (1–4), Medium (5–9), Moderate (10–12), High (15–16), and
Critical (20–25). Scores in the gaps cannot occur with integer levels 1–5.
Severity badges use numeric levels rather than translated names.

Upgrading to 19.0.2.1.0 replaces the active matrix with these defaults. Existing
levels with values 1–5 retain their record IDs but are renamed; other levels and
old combinations are archived. Existing inherent risks are recalculated, while
stored residual risk labels are mapped by their former risk-level value. Review
residual risk configurations and historical reports after upgrading.

The consolidation of the former addons targets new installations. Their existing
databases and dependent external modules are not migrated automatically.

Control design and effectiveness criteria each use the five shared ratings from
Ineffective (1) through Optimal (5). Residual risk is seeded for every pair of
inherent-risk and effectiveness levels. If multiple implemented or approved
controls affect a risk, the most common effectiveness rating is used; ties use
the lower rating to avoid understating residual risk. Updating a control's
status, rating, or linked risks recalculates the affected residual risk.
