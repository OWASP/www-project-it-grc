from odoo import SUPERUSER_ID, api, _


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})

    cr.execute("SELECT llm_model_id, provider_name FROM grcbit_ai_150_providers ORDER BY llm_model_id")
    for model_id, provider_name in cr.fetchall():
        provider = env["third.party"].search([("name", "=", provider_name)], limit=1)
        if not provider:
            provider = env["third.party"].create({
                "name": provider_name,
                "description": _("Imported from the previous LLM provider field."),
            })
        env["llm.model"].browse(model_id).provider = provider

    if "ai.application.business.process" in env:
        cr.execute("SELECT application_id, business_process_id FROM grcbit_ai_150_app_process")
        for application_id, process_id in cr.fetchall():
            env["ai.application.business.process"].create({
                "application_id": application_id,
                "business_process_id": process_id,
            })

    cr.execute("SELECT application_id, knowledge_source_id FROM grcbit_ai_150_app_knowledge")
    for application_id, source_id in cr.fetchall():
        application = env["ai.application"].browse(application_id).exists()
        source = env["ai.knowledge.source"].browse(source_id).exists()
        if application and source and "knowledge_source_ids" in application._fields:
            application.knowledge_source_ids = [(4, source.id)]

    cr.execute("SELECT * FROM grcbit_ai_150_mcp ORDER BY old_id")
    mcp_rows = cr.dictfetchall()
    cr.execute("SELECT assignment_id, tool_id FROM grcbit_ai_150_mcp_tools")
    tools_by_assignment = {}
    for assignment_id, tool_id in cr.fetchall():
        tools_by_assignment.setdefault(assignment_id, []).append(tool_id)

    migrated_ids = {}
    integration_model = env["ai.integration"]
    for old in mcp_rows:
        agent = env["ai.agent"].browse(old["agent_id"]).exists()
        server = env["mcp.server"].browse(old["mcp_server_id"]).exists()
        if not agent or not server:
            continue
        values = {
            "name": "%s - %s" % (agent.name, server.name),
            "integration_type": "mcp",
            "company_id": agent.company_id.id,
            "agent_id": agent.id,
            "mcp_server_id": server.id,
            "third_party_id": server.third_party_id.id,
            "active": old["active"],
            "enabled": old["enabled"],
            "connection_type": old["connection_type"],
            "authentication_type": old["authentication_type"],
            "identity_type": old["identity_type"],
            "trust_level": old["trust_level"],
            "management_scope": old["management_scope"],
            "allow_read": old["allow_read"],
            "allow_write": old["allow_write"],
            "allow_delete": old["allow_delete"],
            "allow_execute": old["allow_execute"],
            "allow_export": old["allow_export"],
            "allowed_tools": old["allowed_tools"],
            "blocked_tools": old["blocked_tools"],
            "tool_allowlist_enforced": old["tool_allowlist_enforced"],
            "human_approval_required": old["human_approval_required"],
            "sensitive_data_access": old["sensitive_data_access"],
            "production_access": old["production_access"],
            "cross_boundary_access": old["cross_boundary_access"],
            "credentials_stored_locally": old["credentials_stored_locally"],
            "secrets_manager_used": old["secrets_manager_used"],
            "logging_enabled": old["logging_enabled"],
            "last_review_date": old["last_review_date"],
            "approved_by_id": old["approved_by_id"],
            "approval_date": old["approval_date"],
            "notes": old["notes"],
            "allowed_tool_ids": [(6, 0, tools_by_assignment.get(old["old_id"], []))],
        }
        migrated_ids[old["old_id"]] = integration_model.create(values).id

    cr.execute("SELECT system_id, connection_id FROM grcbit_ai_150_system_mcp")
    for system_id, old_connection_id in cr.fetchall():
        integration_id = migrated_ids.get(old_connection_id)
        if integration_id:
            cr.execute(
                "INSERT INTO ai_system_integration_rel (system_id, integration_id) "
                "VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (system_id, integration_id),
            )

    cr.execute("DROP TABLE grcbit_ai_150_providers")
    cr.execute("DROP TABLE grcbit_ai_150_app_process")
    cr.execute("DROP TABLE grcbit_ai_150_app_knowledge")
    cr.execute("DROP TABLE grcbit_ai_150_mcp_tools")
    cr.execute("DROP TABLE grcbit_ai_150_system_mcp")
    cr.execute("DROP TABLE grcbit_ai_150_mcp")
