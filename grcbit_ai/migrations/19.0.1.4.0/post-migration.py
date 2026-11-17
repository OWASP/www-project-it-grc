from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    relations = {
        "application": ("ai_system_application_rel", "application_id"),
        "agent": ("ai_system_agent_rel", "agent_id"),
        "host": ("ai_system_host_rel", "host_id"),
        "integration": ("ai_system_integration_rel", "integration_id"),
        "use_case": ("ai_system_use_case_rel", "use_case_id"),
        "ai_app": ("ai_system_ai_app_rel", "app_id"),
        "capability": ("ai_system_mcp_capability_rel", "capability_id"),
        "connection": ("ai_system_mcp_connection_rel", "connection_id"),
        "server": ("ai_system_mcp_server_rel", "server_id"),
        "tool": ("ai_system_mcp_tool_rel", "tool_id"),
        "knowledge": ("ai_system_knowledge_source_rel", "knowledge_source_id"),
        "llm": ("ai_system_llm_model_rel", "llm_model_id"),
    }
    for kind, (table, column) in relations.items():
        cr.execute(
            f'INSERT INTO "{table}" (system_id, "{column}") '
            "SELECT system_id, target_id FROM grcbit_ai_140_links WHERE kind = %s "
            "ON CONFLICT DO NOTHING",
            (kind,),
        )

    columns = (
        "mcp_server_id", "enabled", "connection_type", "authentication_type", "identity_type",
        "trust_level", "management_scope", "allow_read", "allow_write", "allow_delete",
        "allow_execute", "allow_export", "allowed_tools", "blocked_tools", "tool_allowlist_enforced",
        "human_approval_required", "sensitive_data_access", "production_access", "cross_boundary_access",
        "credentials_stored_locally", "secrets_manager_used", "logging_enabled", "last_review_date",
        "approved_by_id", "approval_date",
    )
    assignments = ", ".join(f'"{column}" = h."{column}"' for column in columns)
    cr.execute(f"""
        UPDATE ai_agent_mcp_connection a SET {assignments},
            active = a.active AND h.active,
            notes = concat_ws(E'\\n', NULLIF(a.notes, ''), NULLIF(h.notes, ''))
        FROM grcbit_ai_140_connections h WHERE a.id = h.assignment_id
    """)
    env = api.Environment(cr, SUPERUSER_ID, {})
    connections = env["ai.agent.mcp.connection"].with_context(active_test=False).search([])
    env.add_to_compute(connections._fields["name"], connections)
    connections._recompute_recordset(["name"])
    cr.execute("DROP TABLE grcbit_ai_140_links")
    cr.execute("DROP TABLE grcbit_ai_140_connections")
