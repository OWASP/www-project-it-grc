def migrate(cr, version):
    from odoo import SUPERUSER_ID, api

    env = api.Environment(cr, SUPERUSER_ID, {})
    if "ai.host" not in env:
        return
    environment_refs = {
        "development": "grcbit_base.it_environment_development",
        "test": "grcbit_base.it_environment_testing",
        "staging": "grcbit_base.it_environment_staging",
        "production": "grcbit_base.it_environment_production",
    }
    hosts = env["ai.host"].search([("it_environment_id", "=", False)])
    for host in hosts:
        environment_ref = environment_refs.get(host.environment)
        if environment_ref:
            environment = env.ref(environment_ref, raise_if_not_found=False)
            if environment:
                host.it_environment_id = environment
