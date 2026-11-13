# Risk management consolidation

`grcbit_risk_management` includes CVSS, threat scenarios and vulnerability management.
Install the Python dependencies declared in its manifest (`cvss`, `json2table` and
`requests`) in the Odoo environment before installing or upgrading the module.

Risk management catalog actions open in list view and offer list and form views.
Many-to-many selectors link existing records without creating records from the selector.
Attachment uploads and form-only configuration wizards are unaffected.

This consolidation targets new installations. Existing databases and external
modules depending on the former addons are not migrated automatically.
