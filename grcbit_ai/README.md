# GRCBIT AI

The module includes Spanish (Spain) translations for its interface, security
rules and scanner messages. Activate Spanish in Odoo and select it in the
user's preferences. On an existing installation, upgrade `grcbit_ai` to load
the updated translations for active languages.

AI Systems link applications, agents, hosts, integrations, use cases, IT
inventory, models, knowledge sources and MCP assets. Agent MCP connections
link an agent directly to its MCP server; MCP scans retain their operational
server, tool and finding relationships.

Before upgrading an existing installation, back up the database. Upgrading from
19.0.1.3.0 moves existing system associations and assigned MCP connection
settings to the new structure. Host MCP connections without an agent are not
migrated. AI System component and TCP port details are removed from the module;
link the relevant IT inventory records to each system instead. Existing host
vendor text is retained in the host description, while the Vendor field uses a
third-party record. Hosts must have distinct names within each company and IT
environment. Installations older than 19.0.1.3.0 must first upgrade to that
version.
