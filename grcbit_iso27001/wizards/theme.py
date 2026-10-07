import base64

from odoo import models, fields, api
from odoo.tools.misc import file_path


class ThemeInh(models.TransientModel):
    _inherit = 'theme.data'

    def icon_change_theme_default(self):
        res = super(ThemeInh,self).icon_change_theme_default()
        menu_item = self.env['ir.ui.menu'].sudo().search([('parent_id', '=', False)])
        for menu in menu_item:
            temp = menu.name
            if menu.name == 'Awareness Campaign':
                img_path = file_path(
                    'grcbit_iso27001/static/src/img/email-marketing.png')
                menu.write({'web_icon_data': base64.b64encode(
                    open(img_path, "rb").read())})
        return res