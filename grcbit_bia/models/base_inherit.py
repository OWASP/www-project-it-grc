from odoo import api, fields, models, _


class BusinessProcessBia(models.Model):
    _inherit = "business.process"

    bia_ids = fields.One2many("grc.bia.analysis", "process_id", string="Business Impact Analyses")
    bia_count = fields.Integer(compute="_compute_bia_summary", string="BIA Count")
    current_bia_id = fields.Many2one("grc.bia.analysis", compute="_compute_bia_summary", string="Current Approved BIA")

    @api.depends_context("company")
    @api.depends("bia_ids.state", "bia_ids.is_current", "bia_ids.company_id")
    def _compute_bia_summary(self):
        for process in self:
            analyses = process.bia_ids.filtered(lambda bia: bia.company_id == self.env.company)
            process.bia_count = len(analyses)
            process.current_bia_id = analyses.filtered(lambda bia: bia.state == "approved" and bia.is_current)[:1]

    def action_view_bia(self):
        self.ensure_one()
        action = self.env.ref("grcbit_bia.action_grc_bia_analysis").read()[0]
        action["domain"] = [("process_id", "=", self.id), ("company_id", "=", self.env.company.id)]
        action["context"] = {
            "default_process_id": self.id,
            "default_owner_id": self.process_owner.id,
            "default_name": _("BIA - %s", self.display_name),
        }
        return action


class ItInventoryBia(models.Model):
    _inherit = "it.inventory"

    bia_relation_ids = fields.One2many("grc.bia.it.relation", "it_inventory_id", string="BIA Relations")
    bia_count = fields.Integer(compute="_compute_bia_count", string="BIA Count")

    @api.depends("bia_relation_ids.analysis_id")
    def _compute_bia_count(self):
        for record in self:
            record.bia_count = len(record.bia_relation_ids.mapped("analysis_id"))

    def action_view_bia(self):
        self.ensure_one()
        action = self.env.ref("grcbit_bia.action_grc_bia_analysis").read()[0]
        action["domain"] = [("id", "in", self.bia_relation_ids.mapped("analysis_id").ids)]
        return action


class DataInventoryBia(models.Model):
    _inherit = "data.inventory"

    bia_relation_ids = fields.One2many("grc.bia.data.relation", "data_inventory_id", string="BIA Relations")
    bia_count = fields.Integer(compute="_compute_bia_count", string="BIA Count")

    @api.depends("bia_relation_ids.analysis_id")
    def _compute_bia_count(self):
        for record in self:
            record.bia_count = len(record.bia_relation_ids.mapped("analysis_id"))

    def action_view_bia(self):
        self.ensure_one()
        action = self.env.ref("grcbit_bia.action_grc_bia_analysis").read()[0]
        action["domain"] = [("id", "in", self.bia_relation_ids.mapped("analysis_id").ids)]
        return action


class ThirdPartyBia(models.Model):
    _inherit = "third.party"

    bia_relation_ids = fields.One2many("grc.bia.third.party.relation", "third_party_id", string="BIA Relations")
    bia_count = fields.Integer(compute="_compute_bia_count", string="BIA Count")

    @api.depends("bia_relation_ids.analysis_id")
    def _compute_bia_count(self):
        for record in self:
            record.bia_count = len(record.bia_relation_ids.mapped("analysis_id"))

    def action_view_bia(self):
        self.ensure_one()
        action = self.env.ref("grcbit_bia.action_grc_bia_analysis").read()[0]
        action["domain"] = [("id", "in", self.bia_relation_ids.mapped("analysis_id").ids)]
        return action
