# -*- coding: utf-8 -*-
"""Prepare grcbit_base catalogs for a safe module upgrade.

The catalog CSV files are loaded on module installation. On upgrades, mark
all their external IDs as noupdate before Odoo processes the data files, so
records are not overwritten. Also attach the stable classification XML IDs
to matching legacy records that were created manually before the catalog CSV
was introduced.
"""

import logging

_logger = logging.getLogger(__name__)

CLASSIFICATIONS = (
    ("data_classification_public", "Public"),
    ("data_classification_internal", "Internal"),
    ("data_classification_confidential", "Confidential"),
    ("data_classification_restricted", "Restricted"),
)
CATALOG_MODELS = ("data.classification", "it.components", "tcp.ports")


def migrate(cr, version):
    if not version:
        return

    for xmlid, canonical_name in CLASSIFICATIONS:
        cr.execute(
            """
            SELECT id
              FROM data_classification
             WHERE lower(btrim(name)) = lower(btrim(%s))
             ORDER BY id
            """,
            [canonical_name],
        )
        matches = cr.fetchall()
        if len(matches) > 1:
            raise RuntimeError(
                "Cannot safely map data.classification %r: multiple records match "
                "(ids=%s). Resolve duplicates before upgrading."
                % (canonical_name, ", ".join(str(row[0]) for row in matches))
            )
        if not matches:
            continue

        record_id = matches[0][0]
        cr.execute(
            """
            INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
            VALUES ('grcbit_base', %s, 'data.classification', %s, TRUE)
            ON CONFLICT (module, name) DO UPDATE SET noupdate = TRUE
            """,
            [xmlid, record_id],
        )

    cr.execute(
        """
        UPDATE ir_model_data
           SET noupdate = TRUE
         WHERE module = 'grcbit_base'
           AND model = ANY(%s)
        """,
        [list(CATALOG_MODELS)],
    )

    # Deactivate old kanban/graph view records and dashboard actions. Their
    # XML definitions are no longer loaded by the current module manifest.
    cr.execute(
        """
        UPDATE ir_ui_view v
           SET active = FALSE
          FROM ir_model_data d
         WHERE d.model = 'ir.ui.view'
           AND d.module = 'grcbit_base'
           AND d.res_id = v.id
           AND v.type IN ('kanban', 'graph')
        """
    )
    cr.execute(
        """
        UPDATE ir_ui_view v
           SET active = FALSE
          FROM ir_model_data d
         WHERE d.model = 'ir.ui.view'
           AND d.module = 'grcbit_base'
           AND d.name = 'main_dashboard'
           AND d.res_id = v.id
        """
    )
    cr.execute(
        """
        UPDATE ir_act_window a
           SET active = FALSE
          FROM ir_model_data d
         WHERE d.model = 'ir.actions.act_window'
           AND d.module = 'grcbit_base'
           AND d.res_id = a.id
           AND d.name IN (
               'third_party_dash', 'data_classification_dash',
               'it_inventory_dash', 'grcbit_dashboard_action'
           )
        """
    )

    _logger.info("grcbit_base catalog IDs protected from future CSV updates")
