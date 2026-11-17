import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    cr.execute("""
        UPDATE ir_ui_menu AS menu
           SET action = NULL
          FROM ir_model_data AS data
         WHERE data.module = 'grcbit_base'
           AND data.name = 'menu_root'
           AND data.model = 'ir.ui.menu'
           AND data.res_id = menu.id
           AND menu.action LIKE 'ir.actions.client,%'
           AND NOT EXISTS (
               SELECT 1 FROM ir_act_client AS action
                WHERE 'ir.actions.client,' || action.id::text = menu.action
           )
        RETURNING menu.id
    """)
    if cr.fetchone():
        _logger.warning("Cleared a missing client action from the GRC root menu")
