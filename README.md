# **grc4ciso (GRC)**

## **Introduction**

This project provides you a GRC (Governance, Risk and Compliance) platform focused to manage Cybersecurity risks, control design and compliance.

With this platform, you can deploy ISO 27001:2022 as an Information Security Management System, perform cybersecurity risk analysis and evaluation, design and implement controls, and generate reports to demonstrate trust to your customers, stakeholders, and regulators—while ensuring compliance with cybersecurity requirements and regulations.

The platform has the following functionalities:

- Asset management.
- Risk Management.
- Control.
- ISMS: Information Security Management System (based on ISO27001:2022).
- Compliance.

## Executive Dashboard

Install `grcbit_dashboard` to open the executive dashboard from the GRC menu.
The compliance chart shows active, applicable versions, with filters for version
and compliance level. For each active requirement under an active objective, it
counts only active, approved control designs: requirements with at least one
such linked control score 100%, and all other requirements score zero. The
percentage is the sum of those scores divided by the number of
requirements; a version without requirements is shown as not assessed. Results
reflect the records accessible to the current user, not an audit of effectiveness.
Circular indicators show each version's percentage, with colors ranging from
red at 0% through yellow at 50% to green at 100%; unassessed versions are gray.
The first dashboard counts active, approved risk factors by inherent and residual risk
level, with filters for risk classification, assessment type and strategic
risk. Classification follows the strategic risks linked to a risk factor,
including both existing relationship types. Risks without a known residual
level are shown separately rather than treated as low risk. The dashboard uses
the current user's access rights and reads the existing risk calculations.
The risk filters are below the heat map so the matrix stays visible on shorter screens.
When `grcbit_iso27001` is installed, an ISMS section shows the average status,
coverage, design and effectiveness of active applicable statements by active
ISO control category. Archived ISO controls are excluded. Categories with no
applicable statements are not assessed. The dashboard reads the stored statement
metrics and respects the user's access to statements, ISO controls and categories.
The existing compliance module already depends on ISO 27001; this dashboard
change adds no new module dependency.
The ISMS dashboard recalculates those metrics using only control designs the
current user can read.

## Roles and access

Assign roles in Odoo user settings after upgrading all installed GRC modules.
Asset Management, Risk Management, Control, ISMS, Compliance and AI each have
Viewer, Contributor and Manager levels. Viewers can read the module's records;
contributors can create and edit operational records; managers can also manage
the module's reference catalogs. Roles grant module-wide access, not access
based on the record owner. Existing AI system company rules still apply.

The Control Approver role is independent: only an approver can approve or
reject a submitted control, and neither its creator nor its submitter can
approve or reject it. A linked employee is required. Existing submitted
controls without a recorded submitter must be returned to design and submitted
again before approval. Risk contributors also need Control Contributor access
to reset a risk with linked controls.

Executive Dashboard Viewer grants the read access needed for the three
dashboards; GRC Auditor adds asset access. AI Security Administrator manages
MCP security rules and is independent of AI Manager. Ordinary users cannot
delete primary business records; relationship rows can be removed as needed.
System administrators remain responsible for user administration and retain
Odoo's administrative powers. Access rights from all installed modules and
other Odoo groups are additive. Review custom ACLs and record rules separately.

Existing Asset Management, Risk Management, Control, ISMS, Compliance and AI
groups become viewer roles. Legacy GRC Consultant, Guest, GRC Admin and old
control workflow groups no longer grant GRC business access: assign appropriate
new roles manually. No users are automatically promoted to contributor,
manager or approver. These permissions do not enforce per-owner or company
isolation outside the existing AI system rules.

## ISO control coverage

Assign individual ISO controls to a control design in its ISO Control tab.
Existing category and statement-to-design links are not converted on upgrade;
assign the ISO controls manually. For each applicable statement, coverage is
100% when at least one active, non-obsolete design covers its ISO control and
0% otherwise. Control status averages the covering designs' workflow scores
(25%, 50%, 75%, 100%); design and effectiveness average their criterion levels
(1-5 mapped to 20-100%). A missing criterion contributes 0%. Non-applicable
statements and statements without covering designs score 0%.

## **Asset Management**

The Risk Register button on a business process, IT inventory item or vendor
shows risk factors directly linked through the corresponding field. It does not
infer risks from related assets or strategic risks. New risks opened from the
button default to that record and assessment type. A risk factor can have at
most one subject: an IT system, business process, vendor, or AI system.
Changing its assessment type clears links to the previous subject. On upgrade,
the link matching the selected type is retained; if no type is selected and
multiple links exist, those ambiguous links are removed. A single legacy link
without a type determines its type.

Risk factors follow a draft, review, approved and obsolete workflow. Approval
records the current user's employee and date; marking a risk obsolete archives
it, and resetting it to draft reactivates it.

The CVSS Calculator on a risk factor evaluates CVSS 3.1 or 4.0 base metrics.
Choose the version, complete the metrics, and save to replace the factor's
current score and vector; existing scores and vectors remain unchanged until
saved. CVSS 4.0 threat, environmental and supplemental metrics are not included.
Before installing or upgrading `grcbit_risk_management`, install the Python
packages `packaging` and `cvss>=3.0` in the Odoo environment (alongside its
existing `json2table` and `requests` dependencies).

Each AI integration can belong to one agent or one application, but not both.
Integrations link IT systems, knowledge sources and data sources through rows
with their own descriptions; data sources reference data inventory assets.
Upgrading to `grcbit_ai` 19.0.1.17.0 removes old AI data sources and their
integration links for manual reassignment. Upgrading from before 19.0.1.15.0 clears existing
integration-agent links for manual reassignment; existing target IT systems
are retained. Removing an LLM model from an agent deletes its usage entry, not
the model itself.
AI forms use the available screen width, including related-record dialogs;
field groups stack on smaller screens.
AI use cases can reference a risk level and data assets. AI system application
links carry a description specific to that system. On upgrade, existing
application links are preserved; removed AI system IT inventory links and their
descriptions are retained in the database table `ai_system_it_inventory_archive`.
For upgrades from before 19.0.1.11.0, older inventory links remain in
`ai_system_it_inventory_legacy`.

Assets that enable the organization to achieve business purposes are identified and managed consistent with their relative importance to organizational objectives and the organization’s risk strategy.

Understanding the organization’s assets (e.g., data, hardware, software, systems, facilities, services, people), suppliers, and related cybersecurity risks enables an organization to prioritize its efforts consistent with its risk management strategy and the mission needs.


```mermaid
graph TD;
    A[Data Asset]--stored, processed, transmitted through-->B[IT System];
    A[Data Asset]--managed in-->C[Business Process];
    A[Data Asset]--accessed by-->D[Suppliers];
```

### **Data Asset**

The primary catalog is the Data Asset Catalog, because ultimately, data is what we aim to protect. If data is exposed or compromised, it can have a significant negative impact on the organization. This module is designed to register the company’s critical data assets.

Some attributes captured here include: asset name, data classification, asset owner, retention period, IT systems and processes where data is managed, and suppliers with access to that data.

Record your data assets in as much detail as possible. This information will allow us to accurately assess potential impacts on the organization and define the most appropriate risk management strategies for these assets.

In the Business Process, IT Asset, and Vendor tabs, use the open button to navigate to the linked record. Relationship descriptions remain editable in the data asset.

<img width="1770" height="615" alt="image" src="https://github.com/user-attachments/assets/62fda848-f5dc-460c-b210-6a8969327a0c" />

#### **Field Descriptions and Guidelines**

The Data Asset module is designed to help organizations register, classify, and manage critical data assets for governance, risk, and compliance purposes. Below are the fields available in this module and their recommended usage:

**Asset Name**

Definition: A unique identifier for the data asset.

Guideline: Use a clear, descriptive name that reflects the type of data and its business relevance.

Example: Cardholder Data, Customer Records, Employee Payroll Information.

**Description**

Definition: A detailed explanation of the data asset.

Guideline: Include the nature of the data, its components, and any regulatory or compliance relevance.

Example: This includes personally identifiable information (PII) associated with the cardholder, such as name, expiration date, primary account number (PAN), service code, PIN, EMV chip data, and card security codes.

**Data Classification**

Definition: Indicates the sensitivity level of the data.

Guideline: Align with organizational data classification policy. Common levels include: Public: Data that can be shared freely. Internal: Data for internal use only. Confidential: Sensitive data requiring protection. Restricted: Highly sensitive data with strict access controls.

Example: Confidential.

**Asset Owner**

Definition: The individual responsible for managing and protecting the data asset.

Guideline: Assign ownership to someone accountable for compliance and security.

Example: Designated employee or department head.

**Retention Period**

Definition: The duration for which the data must be retained.

Guideline: Specify in years, months, or days, based on legal and business requirements.

Example: 2 years.

**Business Impact Analysis (BIA) Section**

This section evaluates the impact of disruption on the data asset: Impact Category: Type of impact (e.g., Financial, Operational, Regulatory). Impact Level: Severity (Low, Medium, High). Disruption Time Value: Numeric value for allowable downtime. Disruption Time Unit: Unit of time (Hours, Days). Disruption Duration Total Hours: Calculated downtime in hours.

Description: Additional details about the impact scenario.

Guideline: Use this section to support risk prioritization and recovery planning.

> [!NOTE]
> **NIST Risk Management Framework (RMF)**
>
> One of the steps of the NIST RMF has to do with Categorize the system and the information processed, stored, and transmitted by the system based on an analysis of the impact of loss. This analisys can be done in the Data Asset module, since here you evaluate the impact of loss of a data asset considering the type of data, processess, IT systems that store, process or transmit the data.
>
> Impact of loss is one of four risk factors considered during risk assessment activities—the other three factors being threats, vulnerabilities, and likelihood of occurrence [SP 800-30]. Organizations leverage risk assessment results when categorizing information and systems.
>

> [!NOTE]
> Ensure all fields are completed accurately to maintain compliance and support risk management.
>
> Regularly review and update data asset records to reflect changes in business processes or regulations.
>
> Align retention and classification policies with applicable standards (e.g., PCI DSS, GDPR, HIPAA).


### **IT System**

This is a high-level catalog of the organization’s critical platforms. It is not intended to be a CMDB (Configuration Management Database), but rather a registry of system platforms that support critical processes or store, transmit, or process critical data.
Some attributes captured here include: system name, description, IT components, IP addresses, URLs, ports, and responsible parties.

In the **IT Component** tab, open a component using the form button to add or edit its TCP ports, business justifications, and internet exposure. Ports previously linked directly to a system appear under **Unassigned TCP Ports** when present; select the appropriate component for each port.

AI systems can describe their IT components and ports in their **IT Components** tab.

IT environments are managed in **Asset Management > IT Environments**. Production, Development, and Staging are provided initially; users with asset-management permissions can add, rename, or archive environments. Existing environments remain assigned to IT systems when upgrading the module.

In a data asset's **Physical Locations** tab, the description belongs to that asset–location association, not the shared location. Existing associations are retained on upgrade with an initially empty association description.

The system's responsible person is selected from employees. Physical locations also use an employee as their point of contact. After upgrading, any previous free-text contact is retained as **Previous Contact**; assign the appropriate employee manually.

<img width="959" alt="image" src="https://github.com/user-attachments/assets/a0b85ffc-6bb2-48d7-b265-c9c711c59bb3">

### **Business Process**

This is a high-level catalog of the processes where critical data is managed. Cybersecurity should be addressed not only from a technical systems perspective, but also by considering the processes in which data is handled, as well as the people and suppliers who have access to it.

<img width="1362" height="252" alt="image" src="https://github.com/user-attachments/assets/b6028b28-cd9f-4d68-949f-262b876a71c9" />

### **Vendors**

Vendors play a vital role in your organization’s operations, but they also introduce significant security and compliance risks. Many suppliers have access to your systems, sensitive data, or processing environments, which makes proper oversight essential.

To safeguard your organization, it is crucial to identify suppliers with access to critical data or systems. This enables you to perform a comprehensive vendor or supplier risk assessment as part of your overall risk management process. Effective supplier risk management helps mitigate potential threats, ensures regulatory compliance, and strengthens your organization’s data protection posture.

Vendor records can include a website and point of contact. When the CVSS module is installed, the **Risk Factors** button opens the vendor's linked risk factors and preselects the vendor when creating a new one.

<img width="1347" height="327" alt="image" src="https://github.com/user-attachments/assets/a2b16344-8784-4e4b-a5ac-d1de43c9ba74" />


### **Reports**

Also you can generate reports and charts about TCP ports, IT components, data classification, business processes.

<img width="959" alt="image" src="https://github.com/user-attachments/assets/b32fcd5d-175c-4bd2-936e-884e26099221">

### **Notes and Tips**

> [!NOTE]
> **RTO (Recovery Time Objective)**
> 
> Definition: The maximum acceptable amount of time that a system, application, or process can be down after a disruption before significantly impacting the organization.
> 
> Focus: Time to restore services.
> 
> Application:
> 
> For IT systems: How long you can tolerate a system being offline (e.g., email server must be restored within 2 hours).
> 
> For business processes: Maximum downtime allowable before operations are severely impacted (e.g., order processing must resume within 4 hours).
> 
> For data assets: How long you can go without accessing critical data.

> [!NOTE]
> **RPO (Recovery Point Objective)**
>
> Definition: The maximum acceptable amount of data loss measured in time, i.e., how far back in time from the point of failure you can go and still recover data without serious consequences.
>
> Focus: Data loss tolerance.
>
> Application:
>
> For IT systems: How frequently data must be backed up (e.g., backups every 15 minutes for transactional databases)
>
> For business processes: How much data associated with a process can be lost (e.g., 30 minutes of unprocessed transactions).
>
> For data assets: Indicates the age of files or data that must be recoverable (e.g., no more than 1 hour of lost data).


## **Risk Management**

Strategic risks display probability, impact and calculated risk levels using the
configured green-to-red level colors. Probability and impact remain editable
in the risk form and organizational profile.

You can evaluate risks using CVSS (Common Vulnerability Score System) calculator integrated in the risk module.

<img width="959" alt="image" src="https://github.com/grcbit/grc4ciso/assets/60721087/21335b85-f667-45c4-9d60-c39e65bbee7e">

The inherent risk is automatically calculated based on the impact and probablity levels assigned to each risk factor.

<img width="959" alt="image" src="https://github.com/grcbit/grc4ciso/assets/60721087/8a4893a7-2adc-4088-bde5-08c57e4a31d0">

Residual risk is also automatically calculated based on the design and effectivenes evaluation of the controls assigned to mitigate risk factors.
Returning a risk factor to draft clears its residual risk and returns all linked
control designs, including archived ones, to design for reassessment.

<img width="959" alt="image" src="https://github.com/grcbit/grc4ciso/assets/60721087/d05a19f6-7998-4794-8582-e458a64bc763">
<img width="959" alt="image" src="https://github.com/grcbit/grc4ciso/assets/60721087/cae1f939-2969-46ad-8d5e-c217113ff3d3">

### **Threat Scenario**

Identify and characterize threat sources of concern, including capability, intent, and targeting characteristics for adversarial threats and range of effects for non-adversarial threats. Organizations identify threat sources of concern and determine the characteristics associated with those threat sources. For adversarial threat sources, assess the capabilities, intentions, and targeting associated with the threat sources. For non-adversarial threat sources, assess the potential range of effects from the threat sources.

<img width="959" alt="image" src="https://github.com/user-attachments/assets/72296e72-6a7e-4773-9368-8e7ad9af09d2">

### **CVE Search**
This feature integrates with www.cve-search.org to retrieve CVE data for risk assessment. This feature helps organizations identify, evaluate, and manage vulnerabilities affecting their assets.
<img width="959" alt="image" src="https://github.com/user-attachments/assets/8595f3bc-d6e7-47c3-b11a-dfeb5360e662">

<img width="959" alt="image" src="https://github.com/user-attachments/assets/b8e7c1aa-52f4-4845-83fa-84d09675b6cd">

## **Control**

Once you identify and evaluate risks, you should design the controls to mitigate such risks, so in the control module you can design, evaluate, and approve controls.
Each control has a flow (draft, designed, implemented, approved), so the controls can be audited and evaluated to ensure they are effective to mitigate risks.

<img width="959" alt="image" src="https://github.com/user-attachments/assets/2699c8f6-306c-4a0e-aed5-586a4be64ccd">

## **Information Security Management System (ISMS)**

New installations load 46 GRC4CISO baseline controls with security attributes, categories, and Spanish translations. Existing installations are not reseeded during upgrades. ISO control IDs are assigned automatically; existing IDs are preserved.

<img width="959" alt="image" src="https://github.com/grcbit/grc4ciso/assets/60721087/c78bc2e8-0ccb-4091-8deb-136f15a441c8">

<img width="959" alt="image" src="https://github.com/grcbit/grc4ciso/assets/60721087/297c9e79-0f83-45b7-ab6c-6ef943e45110">

<img width="959" alt="image" src="https://github.com/grcbit/grc4ciso/assets/60721087/911eb6a7-1bf0-426c-a632-f056c7596e21">

Statement of applicability are related to controls, so you can show evidence of compliance with each requirement of the ISO27001 standard. This also ensures that the selected controls are aligned with the identified risks.
Each statement requires a reason for inclusion or exclusion. Before upgrading
the ISO 27001 module, complete any existing statements with a missing reason.
The status is calculated based on the controls that are related to each requirement, so you can link it with policies, procedures or evidences that demonstrate its implementation.

<img width="959" alt="image" src="https://github.com/user-attachments/assets/8aa2bacd-019f-4a7e-9d2c-da70e9040251">


Also, you can get reports and charts about the Information Security Management System status.

<img width="959" alt="image" src="https://github.com/user-attachments/assets/deed9426-47e6-4dd2-aeda-5d2f576f4063">

<img width="959" alt="image" src="https://github.com/user-attachments/assets/cff0da5b-1be5-4fc1-a098-9d17c60bc888">

## **Compliance**

Stay compliant with cybersecurity frameworks. The platform also can be used to show compliance with legal, external or other compliance requirements like PCI, NIST, CIS Controls and OWASP.

Mark a compliance version as **Is Applicable** to show its requirements in the Control Design compliance tab and make them available for selection. Versions are not applicable by default, including existing versions after upgrading. Existing mappings to non-applicable versions are preserved and become visible again when the version is marked applicable.

<img width="959" alt="image" src="https://github.com/user-attachments/assets/83e2d39b-59d1-423a-9a98-7d4e144dd2a4">

In this module you can register the controls associated to each compliance requirement, so you can link it with policies, procedures or evidence that demonstrate its implementation. You can also get reports and charts about compliance status. 

<img width="959" alt="image" src="https://github.com/user-attachments/assets/64a113e4-976a-4b0f-8dd9-a1816d97d8de">

<img width="959" alt="image" src="https://github.com/grcbit/grc4ciso/assets/60721087/47dc3712-03dc-4d15-aee8-0aa61769d6c8">

## **RBAC**

In this module basically you manage users, roles and privileges. 
If necessary, you can activate two factor authentication to users.

### **grc4ciso Roles**

R - Read, W - Write, C - Create, u - Unlink

|         | Asset Management | ISMS | Risk Management| Control | Compliance | Settings|
| --------|-------------|-------|------------|------------|------------|------------|
| GRC Admin | RWCU | RWCU | RWCU | RWCU | RWCU | RWCU |
| GRC Consultant |RWCU|RWCU|RWCU|RWCU|RWCU|RWCU|
| Asset Management|RWCU|R|R|R|R|R|
| ISMS |R|RWCU|R|R|R|R|
| Risk Management|R|R|RWCU|R|R|R|
| Control|R|R|R|RWCU|R|R|
| Compliance |R|R|R|R|RWCU|R|
| Guest|R|R|R|R|R|R|

## **Other Functionalities**

Since this project is built on the Odoo platform, you can leverage its native functionalities to streamline your processes.

Tracking Changes: Every modification to a record is automatically logged, providing full visibility and a reliable audit trail of all changes.

<img width="1032" height="497" alt="image" src="https://github.com/user-attachments/assets/907d448d-6921-4497-9928-0f618fde1684" />

Notifications and Collaboration: You can send notifications to other users to share updates, requirements, or any information that fosters collaboration.

<img width="959" alt="image" src="https://github.com/user-attachments/assets/603bf3d7-798c-43e9-a8b4-98f7481f9450">

Activity Scheduling: Schedule activities such as risk assessments, set due dates, and assign owners to ensure accountability and timely execution.

<img width="1672" height="590" alt="image" src="https://github.com/user-attachments/assets/e0110234-164b-48d9-9943-20fe98ce7d56" />



## Docker deployment

This Compose setup builds an Odoo 19 Community image containing the six GRCBIT
modules and their Python dependencies, and runs it with PostgreSQL 16. PostgreSQL
is not published on the host. The database and Odoo filestore are stored in
separate Docker volumes.

### Prerequisites

- Docker Engine and the Docker Compose v2 plugin (`docker compose version`).
- Git and free local TCP ports 8069 and 8072.
- Permission to run Docker commands. Docker access is privileged; protect the
  host and Docker daemon.

### First installation

1. Clone the `19.0` branch and prepare the local configuration:

   ```sh
   git clone --branch 19.0 https://github.com/hackdoo/grc4ciso-community.git
   cd grc4ciso-community
   cp .env.example .env
   cp config/odoo.conf.example config/odoo.conf
   chmod 600 .env config/odoo.conf
   ```

2. Edit `.env` and replace `POSTGRES_PASSWORD` with a strong random password.
   Edit `config/odoo.conf` and replace `admin_passwd` with a **different**
   strong random master password. These files are ignored by Git; do not
   commit or share them. Compose passes the database password through container
   environment variables, which Docker administrators can inspect.

   Odoo runs as UID 100 in the official image and must be able to read its
   configuration. On a standard Linux Docker host, give that UID ownership of
   the configuration file while keeping it private:

   ```sh
   sudo chown 100:101 config/odoo.conf
   ```

   With rootless Docker, user namespaces, or Docker Desktop, adjust host file
   permissions for the mapped container user instead. Keep `.env` readable by
   the account running Compose. After changing ownership, later edits to
   `config/odoo.conf` may require `sudo`.

3. Build and start the services:

   ```sh
   docker compose up -d --build
   docker compose ps
   docker compose logs -f odoo
   ```

4. Open **http://localhost:8069**. Create a database using the Odoo master
   password from `config/odoo.conf`, and choose a separate administrator login
   and password. From a remote host, use an SSH tunnel or a properly configured
   HTTPS reverse proxy; the default bind address accepts local connections only.

5. In Odoo, enable developer mode, open **Apps**, and select **Update Apps
   List**. Remove the default Apps filter when searching for technical module
   names. Install `grcbit_base`, `grcbit_risk_management`, `grcbit_iso27001`,
   and `grcbit_compliance`. Install `grcbit_dashboard` and `grcbit_ai` if needed.
   Odoo also installs declared module dependencies automatically. Assign GRC
   roles to users as described in **Roles and access** above.

To change the host ports, edit `ODOO_PORT` (8069) or `ODOO_GEVENT_PORT` (8072)
in `.env` and run `docker compose up -d`. Both use `ODOO_BIND_ADDRESS`.
Port 8072 is mapped for Odoo's gevent/WebSocket service when multiprocess mode
is configured; the default single-process setup may not listen on it. If using
a reverse proxy in multiprocess mode, route WebSocket traffic to that service.
Avoid setting `ODOO_BIND_ADDRESS=0.0.0.0` without a firewall and HTTPS
protection.

### Upgrade

Before upgrading, back up **both** the Odoo database and its matching filestore,
and verify the backup can be restored. For a small deployment, Odoo's database
manager can create a ZIP backup including the filestore and restore it from
the same interface. Protect the backup and master password. Review the module
migration notes, including the AI notes below. In the repository directory:

```sh
git pull --ff-only origin 19.0
docker compose build
docker compose stop odoo
docker compose run --rm --no-deps odoo -d YOUR_DATABASE -u grcbit_base,grcbit_risk_management,grcbit_iso27001,grcbit_compliance,grcbit_dashboard,grcbit_ai --stop-after-init
docker compose up -d
```

Replace `YOUR_DATABASE` with the actual database name and remove any modules
that are not installed from the `-u` list. Run the upgrade for each database.
If an upgrade fails, inspect the output and do not restart normal operations
until the failure is resolved. Changing `POSTGRES_PASSWORD` in `.env` alone
does not change the password in an existing PostgreSQL volume; update the
database role password and the configuration together.

`docker compose down` stops and removes the containers but retains the named
volumes. **Do not use `docker compose down -v`** unless you intend to delete
both the database and filestore.

### Production security

This is a starting configuration, not a fully hardened production deployment.
Use a reverse proxy with TLS, restrict network and database-manager access,
configure Odoo appropriately for the trusted proxy, maintain regular tested
backups, and patch the host and images. For reproducible deployments, pin image
digests and Python dependency versions and review them when updating. The
included PostgreSQL bootstrap user is a superuser; review database privileges
and separation for your environment.

### Upgrading GRCBIT AI

Version `19.0.1.1.0` enforces uniqueness for AI hosts (name, environment and
company), host–MCP server connections, and MCP security rule codes. Before the
upgrade, back up the database and resolve any duplicate records and their
references. If duplicates exist, the upgrade stops and reports their record IDs;
it does not delete or merge records. Archived records also count toward the
uniqueness constraints, so archiving a duplicate alone is not sufficient.

## **Import data**

To import data to your database, you can use "Favorites" --> "Import records" option.  
<img width="959" alt="image" src="https://github.com/user-attachments/assets/6d6f9497-0186-441b-93dc-5f493a4ba6b7">

Data repository: https://github.com/grcbit/grc4ciso-data-1 

## **Demo**

- https://democommunity.grc4ciso.com/
- guest / guest123

## **Contact**

- email: rodolfo.lopez@outlook.com
