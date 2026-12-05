def migrate(cr, version):
    cr.execute("DELETE FROM mcp_trifecta_scorecard")
