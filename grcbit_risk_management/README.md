# Risk management consolidation

`grcbit_risk_management` includes CVSS, threat scenarios and vulnerability management.
Install the Python dependencies declared in its manifest (`cvss`, `json2table` and
`requests`) in the Odoo environment before installing or upgrading the module.

Organizational profiles centralize context, issues, stakeholders, requirements,
objectives, products/services, strategic risks and links to existing asset
catalogs. Submit a profile for review and approve it from its form; reopening a
profile as draft clears its approval. Obsolete profiles are archived.

On upgrade, existing profile text is converted to HTML as literal text. The
company on existing profiles defaults to the current company during the upgrade;
verify it when using multiple companies. Existing objectives, products/services
and strategic risks remain unassigned because older versions did not associate
them with a profile. Assign their **Perfil organizacional** in their existing
catalog forms; they then appear in the corresponding profile tab. Archived
records can be found with the Archived search filter. Record IDs and existing
risk-factor, objective and risk-category relationships are retained. The model
names `company.objective`, `company.product.service`, `company.risk` and
`organizational.profile` are unchanged; their older Python definitions have
been replaced rather than introducing duplicate models. Legacy profile,
objective and risk names that were empty remain empty and should be completed.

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

The risk and impact categories include the IT/cybersecurity defaults. Names and
descriptions of the seeded risk catalogues are available in English and Spanish.
Activate Spanish in Odoo and select it in user preferences. Stored risk labels
remain in English for calculations and integrations; badges and reports display
the corresponding translated risk level.

On upgrade, a category already present with the same English name is reused,
including archived records; custom descriptions are preserved. Its default
name can be translated without replacing a custom description. Default
categories are not overwritten on later upgrades.
When adding future catalogue data, mark user-facing fields as translatable and
provide Spanish translations for each seeded value, including descriptions.
