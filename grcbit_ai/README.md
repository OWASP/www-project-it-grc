# GRCBIT AI

The module includes Spanish (Spain) translations for its interface, security
rules and scanner messages. Activate Spanish in Odoo and select it in the
user's preferences. On an existing installation, upgrade `grcbit_ai` to load
the updated translations for active languages.

AI Systems link applications, agents, use cases, IT inventory and knowledge
sources. IT inventory links have their own descriptions. Agents retain their
integrations and model associations; MCP scans retain their operational server,
tool and finding relationships.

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
