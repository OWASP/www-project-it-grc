from collections import defaultdict

from odoo import _, api, models
from odoo.exceptions import ValidationError
from odoo.osv import expression

from .dashboard_access import check_dashboard_access


class RiskFactor(models.Model):
    _inherit = 'risk.factor'

    @api.model
    def get_executive_isms_dashboard(self, category_id=False):
        check_dashboard_access(self, 'grcbit_base.group_isms')
        if 'statement.applicability' not in self.env:
            return {'available': False}

        categories = self.env['control.category'].with_context(active_test=False).search(
            [('active', '=', True)], order='id_control_category, id',
        )
        options = [{'id': category.id, 'name': category.name} for category in categories]
        if category_id and category_id not in categories.ids:
            raise ValidationError(_("The selected dashboard filter is not available."))
        if category_id:
            categories = categories.filtered(lambda category: category.id == category_id)

        controls = self.env['iso.control'].with_context(active_test=False).search([
            ('active', '=', True), ('control_category_id', 'in', categories.ids),
        ])
        statements = self.env['statement.applicability'].with_context(active_test=False).search([
            ('active', '=', True), ('is_applicable', '=', True), ('name', 'in', controls.ids),
        ])
        designs = self.env['control.design'].with_context(active_test=False).search([
            ('active', '=', True), ('state', '!=', 'obsolete'), ('iso_control_id', 'in', controls.ids),
        ])
        by_control = {control.id: self.env['control.design'] for control in controls}
        for design in designs:
            for control in design.iso_control_id:
                if control.id in by_control:
                    by_control[control.id] |= design
        state_scores = {'design': 25, 'in_progress': 50, 'implemented': 75, 'approved': 100}
        metrics = ('control_status', 'control_coverage_percentage', 'iso_control_design', 'iso_control_effectiveness')
        grouped = {category.id: [] for category in categories}
        for statement in statements:
            covering = by_control[statement.name.id]
            count = len(covering)
            grouped[statement.control_category_id.id].append({
                'id': statement.id,
                'control_status': sum(state_scores.get(item.state, 0) for item in covering) / count if count else 0,
                'control_coverage_percentage': 100 if count else 0,
                'iso_control_design': sum(min(100, max(0, item.control_design_criteria_id.level * 20)) for item in covering) / count if count else 0,
                'iso_control_effectiveness': sum(min(100, max(0, item.control_evaluation_criteria_id.level * 20)) for item in covering) / count if count else 0,
            })

        rows = []
        for category in categories:
            items = grouped[category.id]
            row = {
                'id': category.id, 'name': category.name, 'total': len(items),
                'statement_ids': [item['id'] for item in items],
            }
            for metric in metrics:
                row[metric] = round(sum(item[metric] for item in items) / len(items), 2) if items else None
            rows.append(row)
        return {'available': True, 'options': options, 'rows': rows}

    @api.model
    def get_executive_risk_dashboard(self, classification_id=False, assessment_type=False, company_risk_id=False):
        check_dashboard_access(self, 'grcbit_base.group_risk_management')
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
        by_level = defaultdict(list)
        by_rating = defaultdict(list)
        for risk in risks:
            by_level[
                source_names.get(risk.inherent_risk, False), source_names.get(risk.residual_risk, False)
            ].append(risk.id)
            by_rating[risk.impact_level_id.id, risk.probability_level_id.id].append(risk.id)
        return {
            'options': options,
            'levels': [{'id': level.id, 'name': level.name} for level in levels],
            'counts': [
                {'inherent_id': inherent_id, 'residual_id': residual_id, 'count': len(ids), 'risk_ids': ids}
                for (inherent_id, residual_id), ids in by_level.items()
            ],
            'matrix': self._get_dashboard_rating_matrix(risks, by_rating),
            'total': len(risks),
        }

    @api.model
    def _get_dashboard_rating_matrix(self, risks, by_rating):
        """Impact x probability matrix, coloured by the configured inherent risk level."""
        axes = {}
        for model, used in (
            ('impact.level', risks.impact_level_id), ('probability.level', risks.probability_level_id),
        ):
            # Archived levels stay visible while a counted risk still uses them.
            axes[model] = self.env[model].with_context(active_test=False).search(
                ['|', ('active', '=', True), ('id', 'in', used.ids)], order='value, id',
            )
        levels = {
            (item.impact_level_id.id, item.probability_level_id.id): item.risk_level_id.id
            for item in self.env['inherent.risk.level'].with_context(active_test=True).search([])
        }
        return {
            'impacts': [{'id': item.id, 'name': item.name} for item in axes['impact.level']],
            'probabilities': [{'id': item.id, 'name': item.name} for item in axes['probability.level']],
            'cells': [
                {
                    'impact_id': impact.id,
                    'probability_id': probability.id,
                    'level_id': levels.get((impact.id, probability.id), False),
                    'risk_ids': by_rating.get((impact.id, probability.id), []),
                }
                for impact in axes['impact.level'] for probability in axes['probability.level']
            ],
        }
