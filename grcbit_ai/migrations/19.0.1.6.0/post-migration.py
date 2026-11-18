from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for xmlid in (
        "ai_agent_mcp_connection_menu",
        "ai_agent_mcp_connection_action",
        "ai_agent_mcp_connection_view_list",
        "ai_agent_mcp_connection_view_form",
    ):
        record = env.ref("grcbit_ai.%s" % xmlid, raise_if_not_found=False)
        if record:
            record.unlink()
