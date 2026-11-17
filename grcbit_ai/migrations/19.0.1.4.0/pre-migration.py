from odoo.exceptions import UserError


def migrate(cr, version):
    cr.execute("SELECT to_regclass('ai_agent_mcp_connection'), to_regclass('ai_system_it_component')")
    if not all(cr.fetchone()):
        raise UserError(
            "Upgrade grcbit_ai to version 19.0.1.3.0 before upgrading to 19.0.1.4.0."
        )

    cr.execute("""
        DELETE FROM ir_ui_view WHERE id IN (
            SELECT res_id FROM ir_model_data
            WHERE module = 'grcbit_ai' AND name = 'view_mcp_server_form_inherit_ai_hosts'
              AND model = 'ir.ui.view'
        )
    """)
    cr.execute("""
        DELETE FROM ir_model_data WHERE module = 'grcbit_ai'
          AND name = 'view_mcp_server_form_inherit_ai_hosts' AND model = 'ir.ui.view'
    """)

    cr.execute("""
        CREATE TABLE grcbit_ai_140_links (
            kind varchar NOT NULL, system_id integer NOT NULL, target_id integer NOT NULL,
            PRIMARY KEY (kind, system_id, target_id)
        )
    """)
    queries = {
        "application": "SELECT ai_system_id, id FROM ai_application",
        "agent": "SELECT ai_system_id, id FROM ai_agent",
        "host": "SELECT ai_system_id, id FROM ai_host",
        "integration": "SELECT ai_system_id, id FROM ai_integration",
        "use_case": """
            SELECT h.ai_system_id, u.id FROM ai_use_case u JOIN ai_host h ON h.id = u.ai_host_id
        """,
        "ai_app": """
            SELECT h.ai_system_id, a.id FROM ai_app a JOIN ai_host h ON h.id = a.ai_host_id
        """,
        "capability": """
            SELECT h.ai_system_id, c.id FROM mcp_client_capability c JOIN ai_host h ON h.id = c.ai_host_id
        """,
        "connection": "SELECT ai_system_id, id FROM ai_agent_mcp_connection",
        "server": """
            SELECT c.ai_system_id, h.mcp_server_id
            FROM ai_agent_mcp_connection c JOIN ai_host_mcp_connection h ON h.id = c.host_connection_id
        """,
        "tool": """
            SELECT c.ai_system_id, t.tool_id
            FROM ai_agent_mcp_connection c JOIN ai_agent_mcp_tool_rel t ON t.assignment_id = c.id
        """,
        "knowledge": """
            SELECT a.ai_system_id, r.knowledge_source_id
            FROM ai_application a JOIN ai_application_knowledge_source_rel r ON r.application_id = a.id
            UNION
            SELECT a.ai_system_id, r.knowledge_source_id
            FROM ai_agent a JOIN ai_agent_knowledge_source_rel r ON r.agent_id = a.id
        """,
        "llm": """
            SELECT a.ai_system_id, r.llm_model_id
            FROM ai_application a JOIN ai_application_llm_model_rel r ON r.application_id = a.id
            UNION
            SELECT a.ai_system_id, r.llm_model_id
            FROM ai_agent a JOIN ai_agent_llm_model_rel r ON r.agent_id = a.id
            UNION
            SELECT h.ai_system_id, r.llm_model_id
            FROM ai_host h JOIN ai_host_llm_model_rel r ON r.ai_host_id = h.id
            UNION
            SELECT a.ai_system_id, k.embedding_model_id
            FROM ai_application a
            JOIN ai_application_knowledge_source_rel r ON r.application_id = a.id
            JOIN ai_knowledge_source k ON k.id = r.knowledge_source_id
            UNION
            SELECT a.ai_system_id, k.embedding_model_id
            FROM ai_agent a
            JOIN ai_agent_knowledge_source_rel r ON r.agent_id = a.id
            JOIN ai_knowledge_source k ON k.id = r.knowledge_source_id
        """,
    }
    for kind, query in queries.items():
        cr.execute(
            "INSERT INTO grcbit_ai_140_links (kind, system_id, target_id) "
            "SELECT %s, system_id, target_id FROM (" + query + ") AS links(system_id, target_id) "
            "WHERE system_id IS NOT NULL AND target_id IS NOT NULL ON CONFLICT DO NOTHING",
            (kind,),
        )

    cr.execute("""
        CREATE TABLE grcbit_ai_140_connections AS
        SELECT a.id AS assignment_id, h.*
        FROM ai_agent_mcp_connection a
        JOIN ai_host_mcp_connection h ON h.id = a.host_connection_id
    """)
    for old_value, external_id in (
        ("development", "it_environment_development"),
        ("test", "it_environment_testing"),
        ("staging", "it_environment_staging"),
        ("production", "it_environment_production"),
    ):
        cr.execute("""
            UPDATE ai_host SET it_environment_id = d.res_id
            FROM ir_model_data d
            WHERE ai_host.it_environment_id IS NULL AND ai_host.environment = %s
              AND d.module = 'grcbit_base' AND d.name = %s AND d.model = 'it.environment'
        """, (old_value, external_id))
    cr.execute("SELECT id FROM ai_host WHERE it_environment_id IS NULL LIMIT 1")
    if cr.fetchone():
        raise UserError("Assign an IT environment to every AI Host before upgrading grcbit_ai.")
    cr.execute("""
        SELECT array_agg(id ORDER BY id) FROM ai_host
        GROUP BY name, it_environment_id, company_id HAVING count(*) > 1 LIMIT 1
    """)
    if cr.fetchone():
        raise UserError("AI Hosts contain duplicate names in the same IT environment and company.")
    cr.execute("""
        UPDATE ai_host
        SET description = concat_ws(E'\\n', NULLIF(description, ''), 'Previous vendor: ' || vendor)
        WHERE vendor IS NOT NULL AND vendor <> ''
    """)

    removed_columns = {
        "ai_application": ("ai_system_id", "ai_host_id"),
        "ai_agent": ("ai_system_id", "ai_host_id"),
        "ai_integration": ("ai_system_id", "ai_application_id", "ai_agent_id"),
        "ai_host": ("ai_system_id", "environment", "vendor"),
        "ai_app": ("ai_host_id",),
        "mcp_client_capability": ("ai_host_id",),
        "ai_use_case": ("ai_host_id",),
        "ai_agent_mcp_connection": ("ai_system_id", "host_connection_id"),
    }
    for table, columns in removed_columns.items():
        for column in columns:
            cr.execute(f'ALTER TABLE "{table}" DROP COLUMN IF EXISTS "{column}"')
