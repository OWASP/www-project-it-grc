from odoo import _, api, models
from odoo.exceptions import ValidationError


class ComplianceVersion(models.Model):
    _inherit = 'compliance.version'

    @api.model
    def get_executive_compliance_dashboard(self, version_id=False, progress=False):
        versions = self.with_context(active_test=False).search([
            ('active', '=', True), ('is_applicable', '=', True),
        ], order='name, id')
        options = [{'id': version.id, 'name': version.name} for version in versions]
        if version_id and version_id not in versions.ids:
            raise ValidationError(_("The selected dashboard filter is not available."))
        if progress and progress not in ('low', 'medium', 'high', 'complete', 'empty'):
            raise ValidationError(_("The selected dashboard filter is not available."))
        if version_id:
            versions = versions.filtered(lambda version: version.id == version_id)

        objectives = self.env['compliance.control.objective'].with_context(active_test=False).search([
            ('active', '=', True), ('compliance_version_id', 'in', versions.ids),
        ])
        requirements = self.env['compliance.control'].with_context(active_test=False).search([
            ('active', '=', True), ('compliance_control_objective_id', 'in', objectives.ids),
        ])
        objective_versions = {objective.id: objective.compliance_version_id.id for objective in objectives}
        requirement_versions = {
            requirement.id: objective_versions[requirement.compliance_control_objective_id.id]
            for requirement in requirements
        }
        totals = {version.id: 0 for version in versions}
        for version in requirement_versions.values():
            totals[version] += 1

        scores = dict.fromkeys(requirement_versions, 0)
        weights = {'design': 25, 'in_progress': 50, 'implemented': 75, 'approved': 100}
        controls = self.env['control.design'].with_context(active_test=False).search([
            ('active', '=', True), ('compliance_control_ids', 'in', requirements.ids),
        ])
        for control in controls:
            if control.state not in weights:
                raise ValidationError(_("A control has an unsupported status for compliance scoring."))
            for requirement in control.compliance_control_ids:
                if requirement.id in scores:
                    scores[requirement.id] = max(scores[requirement.id], weights[control.state])

        weighted_totals = dict.fromkeys(totals, 0)
        covered = dict.fromkeys(totals, 0)
        for requirement_id, score in scores.items():
            version = requirement_versions[requirement_id]
            weighted_totals[version] += score
            covered[version] += bool(score)

        rows = []
        for version in versions:
            total = totals[version.id]
            score = weighted_totals[version.id]
            percentage = score / total if total else None
            band = (
                'empty' if percentage is None else
                'low' if percentage < 50 else
                'medium' if percentage < 75 else
                'high' if percentage < 100 else 'complete'
            )
            if not progress or progress == band:
                rows.append({
                    'id': version.id,
                    'name': version.name,
                    'percentage': min(round(percentage, 2), 99.99) if percentage is not None and percentage < 100 else percentage,
                    'total': total,
                    'covered': covered[version.id],
                })
        rows.sort(key=lambda row: (row['percentage'] is None, row['percentage'] or 0, row['name']))
        return {'options': options, 'rows': rows}
