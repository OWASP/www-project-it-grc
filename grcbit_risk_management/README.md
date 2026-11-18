# Risk management consolidation

`grcbit_risk_management` includes CVSS, threat scenarios and vulnerability management.
Install the Python dependencies declared in its manifest (`cvss`, `json2table` and
`requests`) in the Odoo environment before installing or upgrading the module.

CVE records are saved without contacting the external service. Use **Download
CVE information** on the form to retrieve or refresh the description from
`cve.circl.lu`; this replaces the previous description only after a successful
response. The download date records the last successful retrieval. Existing
download dates are retained on upgrade.

CVE records require an IT inventory and a CVE ID. From 19.0.2.14.0 the
previous IT component is no longer a field on the CVE. A component can belong
to multiple inventories, so the former component ID is preserved in the
`common_vulnerability_exposure.legacy_it_component_id` database column and
inventories are not guessed. Assign an IT inventory to each existing CVE and
complete any missing CVE IDs. Odoo may be unable to add database NOT NULL
constraints while legacy records are incomplete; update the module again after
completing them. New records and changes to either required field are validated
even before the database constraints can be applied.

Risk factors link directly to CVE records in the **CVE** tab. Use **Open CVE**
to view a related vulnerability's details. Version 19.0.2.16.0 fixes upgrades
from earlier versions that could fail while validating the previous CVE view.

Organizational profiles centralize context, issues, stakeholders, requirements,
objectives, products/services, strategic risks and links to existing asset
catalogs. Submit a profile for review and approve it from its form; reopening a
profile as draft clears its approval. Obsolete profiles are archived.
The profile description supports HTML but its changes are not tracked in the
chatter, because Odoo 19 does not support tracking HTML fields.

On upgrade from versions earlier than 19.0.2.5.0, existing profile text is
converted to HTML as literal text. Existing objectives, products/services
and strategic risks remain unassigned because older versions did not associate
them with a profile. Assign their **Perfil organizacional** in their existing
catalog forms; they then appear in the corresponding profile tab. Archived
records can be found with the Archived search filter. Record IDs and existing
risk-factor, objective and risk-category relationships are retained. The model
names `company.objective`, `company.product.service`, `company.risk` and
`organizational.profile` are unchanged; their older Python definitions have
been replaced rather than introducing duplicate models. Legacy profile,
objective and risk names that were empty remain empty and should be completed.

Issue categories are configurable under **Context > Issue Categories**;
existing category selections are migrated to that catalog. Dates in the profile
use the numeric format of the user's language so the year is shown.

Starting with 19.0.2.6.0, company and profile owner are no longer profile
fields; the owner fields on issues, stakeholders, requirements and
products/services are also removed. Old values remain in legacy database
columns. Objective and strategic-risk owners and profile approvers are employees.
During upgrade, a user is matched to their employee in the former profile's
company, or in the user's company for unassigned objectives and risks. If no
match exists, the employee is left empty and the previous login is shown on the
record for manual assignment; an unmatched historical approver can be edited
on the profile. A new approval requires the current user to have an employee
in the current company.

The strategic risk level is computed from the active inherent risk matrix and
is empty with a warning if the chosen probability/impact combination is missing.
Historical likelihood and impact values are mapped to their catalog levels by
numeric value. Version 19.0.2.7.0 removes the former free-text residual risk
and its stored values; it is not the calculated inherent risk level.
The original likelihood, impact and user IDs remain in legacy database columns.
When a strategic risk's treatment is **Aceptar**, an acceptance justification
is required. Existing accepted risks without one must be completed when their
treatment or justification is edited.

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
