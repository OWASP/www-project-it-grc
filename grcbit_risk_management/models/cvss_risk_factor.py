# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


def _action_open_risk_factors(record, relation_field, assessment_type):
    record.ensure_one()
    action = record.env['ir.actions.actions']._for_xml_id('grcbit_risk_management.risk_factor_action')
    action['domain'] = [(relation_field, '=', record.id)]
    action['context'] = {
        'default_' + relation_field: record.id,
        'default_risk_assessment_type': assessment_type,
    }
    return action


class RiskFactorInh(models.Model):
    _inherit = 'risk.factor'

    risk_assessment_type = fields.Selection(
        [
            ('it_system', 'IT System'),
            ('process', 'Process'),
            ('vendor', 'Vendor'),
            ('physical_location', 'Physical Location'),
        ],
        string="Risk Assessment Type",
    )
    business_process_id = fields.Many2one('business.process', string='Business Process')
    third_party_id = fields.Many2one('third.party', string='Third Party')
    physical_location_id = fields.Many2one('physical.location', string='Physical Location')
    score = fields.Float(string="Score", digits=(1,1))
    vector = fields.Char(string="Vector")
    common_vulnerability_exposure_ids = fields.Many2many(
        'common.vulnerability.exposure',
        'risk_factor_common_vulnerability_exposure_rel',
        'risk_factor_id',
        'vulnerability_id',
        string='CVEs',
    )

    @api.constrains('score')
    def _check_score_nonnegative(self):
        if any(record.score < 0 for record in self):
            raise ValidationError(_("CVSS Score cannot be negative."))

    @api.model
    def _assessment_relation_fields(self):
        relations = {
            'it_system': 'it_inventory_id',
            'process': 'business_process_id',
            'vendor': 'third_party_id',
            'physical_location': 'physical_location_id',
        }
        if 'ai_system_id' in self._fields:
            relations['ai_system'] = 'ai_system_id'
        return relations

    @api.model
    def _normalize_assessment_values(self, vals, defaults=None):
        vals = dict(vals)
        relations = self._assessment_relation_fields()
        selected = [(kind, field) for kind, field in relations.items() if vals.get(field)]
        if len(selected) > 1:
            raise ValidationError(self.env._("A risk factor can be linked to only one assessment subject."))
        if selected:
            kind, field = selected[0]
            if 'risk_assessment_type' in vals and vals['risk_assessment_type'] != kind:
                raise ValidationError(self.env._("The assessment subject must match the assessment type."))
            vals['risk_assessment_type'] = kind
        elif 'risk_assessment_type' not in vals:
            if defaults is None:
                return vals
            vals['risk_assessment_type'] = defaults.get('risk_assessment_type')
            default_fields = [
                (kind, field) for kind, field in relations.items()
                if field not in vals and defaults.get(field)
            ]
            if not vals['risk_assessment_type'] and len(default_fields) == 1:
                vals['risk_assessment_type'] = default_fields[0][0]
        keep = relations.get(vals['risk_assessment_type'])
        for field in relations.values():
            if field != keep:
                vals[field] = False
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        relations = self._assessment_relation_fields()
        defaults = self.default_get(['risk_assessment_type'] + list(relations.values()))
        normalized = []
        for vals in vals_list:
            for name in vals:
                if name in self._fields:
                    self._check_field_access(self._fields[name], 'write')
            values = self._normalize_assessment_values(vals, defaults)
            normalized.append({
                key: value for key, value in values.items()
                if key not in relations.values() or self._has_field_access(self._fields[key], 'write')
            })
        return super().create(normalized)

    def write(self, vals):
        self.check_access('write')
        for name in vals:
            if name in self._fields:
                self._check_field_access(self._fields[name], 'write')
        values = self._normalize_assessment_values(vals)
        for field in self._assessment_relation_fields().values():
            if field in values and not self._has_field_access(self._fields[field], 'write'):
                values.pop(field)
                super(RiskFactorInh, self.sudo()).write({field: False})
        return super().write(values)

    @api.onchange('risk_assessment_type')
    def _onchange_assessment_type_clear_subjects(self):
        relations = self._assessment_relation_fields()
        for record in self:
            keep = relations.get(record.risk_assessment_type)
            for field in relations.values():
                if field != keep and record._has_field_access(record._fields[field], 'write'):
                    record[field] = False


class ThirdParty(models.Model):
    _inherit = 'third.party'

    def action_open_risk_factors(self):
        return _action_open_risk_factors(self, 'third_party_id', 'vendor')


class PhysicalLocation(models.Model):
    _inherit = 'physical.location'

    def action_open_risk_factors(self):
        return _action_open_risk_factors(self, 'physical_location_id', 'physical_location')


class ItInventory(models.Model):
    _inherit = 'it.inventory'

    def action_open_risk_factors(self):
        return _action_open_risk_factors(self, 'it_inventory_id', 'it_system')


class BusinessProcess(models.Model):
    _inherit = 'business.process'

    def action_open_risk_factors(self):
        return _action_open_risk_factors(self, 'business_process_id', 'process')