# Risk management consolidation

`grcbit_risk_management` includes CVSS, threat scenarios and vulnerability management.
Install the Python dependencies declared in its manifest (`cvss`, `json2table` and
`requests`) in the Odoo environment before installing the module. This branch
supports fresh installations only; migration from earlier versions is not supported.

CVE records are saved without contacting the external service. Use **Download
CVE information** on the form to retrieve or refresh the description from
`cve.circl.lu`; this replaces the previous description only after a successful
response. The download date records the last successful retrieval.

CVE records require an IT inventory and a CVE ID.

Risk factors link directly to CVE records in the **CVE** tab. Use **Open CVE**
to view a related vulnerability's details.

Organizational profiles centralize context, issues, stakeholders, requirements,
objectives, products/services, strategic risks and links to existing asset
catalogs. Submit a profile for review and approve it from its form; reopening a
profile as draft clears its approval. Obsolete profiles are archived.
The profile description supports HTML but its changes are not tracked in the
chatter, because Odoo 19 does not support tracking HTML fields.

Issue categories are configurable under **Context > Issue Categories**;
dates in the profile use the numeric format of the user's language.

Objective and strategic-risk owners and profile approvers are users.
Review and approval actions record the current user without requiring a linked
employee. Risk, control and activity responsibles are optional.

The strategic risk level is computed from the active inherent risk matrix and
is empty with a warning if the chosen probability/impact combination is missing.
When a strategic risk's treatment is **Aceptar**, an acceptance justification
is required.

Risk factor controls show their design and effectiveness evaluations. The
**Strategic Risk** tab shows each linked risk's current level and opens its
details using **View Details**.

Risk management catalog actions open in list view and offer list and form views.
Many-to-many selectors link existing records without creating records from the selector.
Attachment uploads and form-only configuration wizards are unaffected.

The risk framework uses five impact and probability levels and a 5x5 inherent
risk matrix. Risk scores are impact multiplied by probability; their configured
categories are Low (1–4), Medium (5–9), Moderate (10–12), High (15–16), and
Critical (20–25). Scores in the gaps cannot occur with integer levels 1–5.
Severity badges use numeric levels rather than translated names.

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

When adding future catalogue data, mark user-facing fields as translatable and
provide Spanish translations for each seeded value, including descriptions.
