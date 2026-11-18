from odoo.exceptions import UserError


def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_agent_mcp_connection'), to_regclass('ai_integration')")
    if not all(cr.fetchone()):
        raise UserError(
            "Upgrade grcbit_ai to version 19.0.1.4.0 before upgrading to 19.0.1.5.0."
        )

    cr.execute("""
        CREATE TABLE grcbit_ai_150_mcp (
            old_id integer PRIMARY KEY, agent_id integer NOT NULL, mcp_server_id integer NOT NULL,
            active boolean, enabled boolean, connection_type varchar, authentication_type varchar,
            identity_type varchar, trust_level varchar, management_scope varchar,
            allow_read boolean, allow_write boolean, allow_delete boolean, allow_execute boolean,
            allow_export boolean, allowed_tools text, blocked_tools text,
            tool_allowlist_enforced boolean, human_approval_required boolean,
            sensitive_data_access boolean, production_access boolean, cross_boundary_access boolean,
            credentials_stored_locally boolean, secrets_manager_used boolean, logging_enabled boolean,
            last_review_date date, approved_by_id integer, approval_date date, notes text
        )
    """)
    cr.execute("""
        INSERT INTO grcbit_ai_150_mcp
        SELECT id, agent_id, mcp_server_id, active, enabled, connection_type, authentication_type,
            identity_type, trust_level, management_scope, allow_read, allow_write, allow_delete,
            allow_execute, allow_export, allowed_tools, blocked_tools, tool_allowlist_enforced,
            human_approval_required, sensitive_data_access, production_access, cross_boundary_access,
            credentials_stored_locally, secrets_manager_used, logging_enabled, last_review_date,
            approved_by_id, approval_date, notes
        FROM ai_agent_mcp_connection
    """)
    cr.execute("""
        CREATE TABLE grcbit_ai_150_mcp_tools AS
        SELECT assignment_id, tool_id FROM ai_agent_mcp_tool_rel
    """)
    cr.execute("""
        CREATE TABLE grcbit_ai_150_system_mcp AS
        SELECT system_id, connection_id FROM ai_system_mcp_connection_rel
    """)

    for table, source, query, target_column in (
        (
            "grcbit_ai_150_app_process",
            "ai_application_business_process_rel",
            "SELECT application_id, business_process_id FROM ai_application_business_process_rel",
            "business_process_id",
        ),
        (
            "grcbit_ai_150_app_knowledge",
            "ai_application_knowledge_source_rel",
            "SELECT application_id, knowledge_source_id FROM ai_application_knowledge_source_rel",
            "knowledge_source_id",
        ),
    ):
        cr.execute("SELECT to_regclass(%s)", (source,))
        if cr.fetchone()[0]:
            cr.execute(f"CREATE TABLE {table} AS {query}")
        else:
            cr.execute(
                f"CREATE TABLE {table} (application_id integer, "
                + target_column + " integer)"
            )

    cr.execute("""
        CREATE TABLE grcbit_ai_150_providers AS
        SELECT id AS llm_model_id, provider AS provider_name FROM llm_model
        WHERE provider IS NOT NULL AND btrim(provider) <> ''
    """)
    cr.execute("ALTER TABLE llm_model DROP COLUMN IF EXISTS provider")

    cr.execute("""
        UPDATE ir_ui_menu SET parent_id = (
            SELECT res_id FROM ir_model_data
            WHERE module = 'grcbit_ai' AND name = 'mcp_menu_group' AND model = 'ir.ui.menu'
        )
        WHERE parent_id = (
            SELECT res_id FROM ir_model_data
            WHERE module = 'grcbit_ai' AND name = 'ai_integration_menu_group' AND model = 'ir.ui.menu'
        )
    """)
    cr.execute("""
        DELETE FROM ir_ui_menu WHERE id = (
            SELECT res_id FROM ir_model_data
            WHERE module = 'grcbit_ai' AND name = 'ai_integration_menu_group' AND model = 'ir.ui.menu'
        )
    """)
    cr.execute("""
        DELETE FROM ir_model_data
        WHERE module = 'grcbit_ai' AND name = 'ai_integration_menu_group' AND model = 'ir.ui.menu'
    """)
