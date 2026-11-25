# GRCBIT AI

The module includes Spanish (Spain) translations for its interface, security
rules and scanner messages. Activate Spanish in Odoo and select it in the
user's preferences. On an existing installation, upgrade `grcbit_ai` to load
the updated translations for active languages.

AI Systems link applications, agents, use cases, IT inventory and components
with their ports. IT inventory links have their own descriptions. Integrations
belong to at most one agent or one application and can link multiple IT systems,
knowledge sources and data sources, with a description for each relationship.
Knowledge sources are shared across companies; integration data sources refer
to existing data inventory assets.

Upgrading to 19.0.1.17.0 deletes the former AI data sources and their
integration links. Assign data inventory assets to integrations manually.

Upgrading to 19.0.1.15.0 clears previous agent-integration associations for
manual reassignment and preserves integration target IT systems as association
rows. The removed integration fields, AI host records, knowledge source fields
and old knowledge source associations are backed up in database tables with the suffix
`19_0_1_15_archive`. Review access to the now shared knowledge source catalog
before upgrading. Back up the database before upgrading.

Upgrading to 19.0.1.12.0 preserves system-agent links as rows with an optional
function. Applications are shared across companies and now use the application
governance fields. Previously archived applications become retired; the former
application owner, purpose, business-process and knowledge-source fields and
system user quantity are no longer available.

Upgrading to 19.0.1.11.0 preserves existing AI System IT inventory links as
description-bearing rows. The vendor, criticality and direct system associations
with hosts, integrations, models, MCP assets and legacy applications are no
longer exposed; the associated records themselves are not deleted.

Before upgrading an existing installation, back up the database. Upgrading from
19.0.1.3.0 moves existing system associations and assigned MCP connection
settings to the new structure. Host MCP connections without an agent are not
migrated. AI System component and TCP port details are removed from the module;
link the relevant IT inventory records to each system instead. Existing host
vendor text is retained in the host description, while the Vendor field uses a
third-party record. Hosts must have distinct names within each company and IT
environment. Installations older than 19.0.1.3.0 must first upgrade to that
version.
