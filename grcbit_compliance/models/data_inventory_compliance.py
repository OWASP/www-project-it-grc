from odoo import _, models, fields, api
from odoo.exceptions import ValidationError

class DataInventoryComplianceVersion(models.Model):
    _name = 'data.inventory.compliance.version'
    _rec_name = 'compliance_version_id'
    
    data_inventory_id = fields.Many2one('data.inventory', string='Data Inventory')
    compliance_version_id = fields.Many2one(
        'compliance.version', string='Compliance Version', required=True,
        domain=[('is_applicable', '=', True)],
    )
    description = fields.Text(string='Description')

    @api.model_create_multi
    def create(self, vals_list):
        default_version = self.default_get(['compliance_version_id']).get('compliance_version_id')
        if any(not vals.get('compliance_version_id', default_version) for vals in vals_list):
            raise ValidationError(_("A compliance version is required."))
        return super().create(vals_list)

    @api.constrains('compliance_version_id')
    def _check_compliance_version(self):
        if any(not record.compliance_version_id for record in self):
            raise ValidationError(_("A compliance version is required."))

class DataInventory(models.Model):
    _inherit = 'data.inventory'
    
    data_inventory_compliance_version_ids = fields.One2many('data.inventory.compliance.version', 'data_inventory_id', string='Compliance Version', tracking=True)