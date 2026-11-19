from collections import Counter

from odoo import _, api, models
from odoo.exceptions import ValidationError
from odoo.osv import expression


class RiskFactor(models.Model):
    _inherit = 'risk.factor'

    @api.model
    def get_executive_risk_dashboard(self, classification_id=False, assessment_type=False, company_risk_id=False):
        company_risks = self.env['company.risk']
        classifications = self.env['risk.classification']
        options = {
            'classifications': [{'id': item.id, 'name': item.name} for item in classifications.search([])],
            'company_risks': [{'id': item.id, 'name': item.display_name} for item in company_risks.search([])],
            'assessment_types': [
                {'id': value, 'name': label}
                for value, label in self.fields_get(['risk_assessment_type'])['risk_assessment_type']['selection']
            ],
        }
        for value, available in (
            (classification_id, options['classifications']),
            (company_risk_id, options['company_risks']),
            (assessment_type, options['assessment_types']),
        ):
            if value and value not in {item['id'] for item in available}:
                raise ValidationError(_("The selected dashboard filter is not available."))

        domain = [('active', '=', True), ('state', '=', 'approved')]
        if assessment_type:
            domain.append(('risk_assessment_type', '=', assessment_type))
        if classification_id or company_risk_id:
            company_domain = []
            if classification_id:
                company_domain.append(('risk_classification', 'in', [classification_id]))
            if company_risk_id:
                company_domain.append(('id', '=', company_risk_id))
            matching_companies = company_risks.search(company_domain)
            links = self.env['risk.factor.company.risk'].search([
                ('company_risk_id', 'in', matching_companies.ids),
            ])
            domain = expression.AND([domain, expression.OR([
                [('company_risk_ids', 'in', matching_companies.ids)],
                [('id', 'in', links.mapped('risk_factor_id').ids)],
            ])])

        risks = self.search(domain)
        levels = self.env['risk.level'].with_context(active_test=False).search([], order='value, id')
        source_names = {level.with_context(lang='en_US').name: level.id for level in levels}
        counts = Counter(
            (source_names.get(risk.inherent_risk, False), source_names.get(risk.residual_risk, False))
            for risk in risks
        )
        return {
            'options': options,
            'levels': [{'id': level.id, 'name': level.name} for level in levels],
            'counts': [
                {'inherent_id': inherent_id, 'residual_id': residual_id, 'count': count}
                for (inherent_id, residual_id), count in counts.items()
            ],
            'total': len(risks),
        }
