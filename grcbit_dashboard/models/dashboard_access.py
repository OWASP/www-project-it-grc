from odoo import _
from odoo.exceptions import AccessError


def check_dashboard_access(self, group):
    if not self.env.su and not self.env.user.has_group(group):
        raise AccessError(_("You do not have access to this dashboard section."))
