# -*- coding: utf-8 -*-
"""Attach stable catalog XML IDs to pre-existing classification records.

This runs before CSV data loading on upgrades, allowing existing manually
created records to be reused instead of creating duplicates or breaking links.
"""

import logging

_logger = logging.getLogger(__name__)

CATALOG = (
    ("data_classification_public", "Public"),
    ("data_classification_internal", "Internal"),
    ("data_classification_confidential", "Confidential"),
    ("data_classification_restricted", "Restricted"),
)


def migrate(cr, version):
    if not version:
        return

    for xmlid, canonical_name in CATALOG:
        cr.execute(
            """
            SELECT id, name
              FROM data_classification
             WHERE lower(btrim(name)) = lower(btrim(%s))
             ORDER BY id
            """,
            [canonical_name],
        )
        matches = cr.fetchall()
        if len(matches) > 1:
            raise RuntimeError(
                "Cannot safely seed data.classification %r: multiple existing "
                "records match (ids=%s). Resolve duplicates before upgrading."
                % (canonical_name, ", ".join(str(row[0]) for row in matches))
            )
        if not matches:
            continue

        record_id = matches[0][0]
        cr.execute(
            """
            INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
            VALUES ('grcbit_base', %s, 'data.classification', %s, FALSE)
            ON CONFLICT (module, name) DO NOTHING
            """,
            [xmlid, record_id],
        )
        _logger.info(
            "Mapped grcbit_base.%s to existing data.classification record %s",
            xmlid,
            record_id,
        )
