import re
from pathlib import Path

from lxml import etree

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase
from odoo.tests.common import new_test_user
from odoo.tools.translate import CodeTranslations, PoFileReader


class TestRiskDashboard(TransactionCase):

    def test_spanish_translation_file_is_readable_by_odoo(self):
        for language in ('es', 'es_MX'):
            path = Path(__file__).resolve().parents[1] / 'i18n' / (language + '.po')
            rows = list(PoFileReader(str(path)))
            code_rows = [row for row in rows if row['type'] == 'code']
            for row in code_rows:
                marker = 'odoo-python' if row['src'] in (
                    'The selected dashboard filter is not available.',
                    'A control has an unsupported status for compliance scoring.',
                    'You do not have access to this dashboard section.',
                ) else 'odoo-javascript'
                self.assertIn(marker, row['comments'], (language, row['src']))
            with path.open('rb') as po_file:
                translations = CodeTranslations._read_code_translations_file(
                    po_file, lambda row: 'odoo-javascript' in row['comments']
                )
            template = etree.parse(str(path.parents[1] / 'static/src/dashboard.xml'))
            texts = {text.strip() for text in template.xpath('//text()') if text.strip()}
            texts -= {'/', '(', ')', '100%'}
            texts.update(template.xpath('//@aria-label'))
            script = (path.parents[1] / 'static/src/dashboard.js').read_text(encoding='utf-8')
            texts.update(re.findall(r'_t\("([^"]+)"', script))
            for source in texts:
                self.assertTrue(translations.get(source), (language, source))

    def test_dashboard_menu_names(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        for xmlid in ('grcbit_base.menu_root', 'grcbit_dashboard.menu_executive_dashboard'):
            menu = self.env.ref(xmlid)
            for lang in ('en_US', 'es_ES', 'es_MX'):
                self.assertEqual(menu.with_context(lang=lang).name, 'GRC4CISO')

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.classification = cls.env['risk.classification'].create({
            'name': 'Dashboard category', 'description': 'Test',
        })
        cls.company_risk = cls.env['company.risk'].create({
            'risk_name': 'Dashboard strategic risk',
            'risk_classification': [Command.link(cls.classification.id)],
        })
        owner = cls.env.user
        values = {
            'consequence': 'Test',
            'responsible': owner.id,
            'quantification': 1,
            'impact_level_id': cls.env.ref('grcbit_risk_management.impact_level_5').id,
            'probability_level_id': cls.env.ref('grcbit_risk_management.probability_level_5').id,
        }
        cls.risks = cls.env['risk.factor'].create([
            dict(values, name='Dashboard IT', risk_assessment_type='it_system',
                 company_risk_ids=[Command.link(cls.company_risk.id)]),
            dict(values, name='Dashboard process', risk_assessment_type='process',
                 risk_factor_company_risk_ids=[Command.create({'company_risk_id': cls.company_risk.id})]),
            dict(values, name='Dashboard archived', risk_assessment_type='vendor',
                 company_risk_ids=[Command.link(cls.company_risk.id)]),
        ])
        cls.risks[0].write({'residual_risk': 'Medium'})
        cls.risks[1].write({'residual_risk': False})
        cls.risks[:2].write({'state': 'approved'})
        cls.risks[2].write({'active': False})

    def test_counts_and_unassessed_residual(self):
        data = self.env['risk.factor'].get_executive_risk_dashboard(
            classification_id=self.classification.id,
        )
        self.assertEqual(data['total'], 2)
        critical = self.env.ref('grcbit_risk_management.risk_level_5').id
        medium = self.env.ref('grcbit_risk_management.risk_level_2').id
        counts = {(row['inherent_id'], row['residual_id']): row['count'] for row in data['counts']}
        self.assertEqual(counts[(critical, medium)], 1)
        self.assertEqual(counts[(critical, False)], 1)
        ids = {(row['inherent_id'], row['residual_id']): row['risk_ids'] for row in data['counts']}
        self.assertEqual(ids[(critical, medium)], self.risks[0].ids)
        self.assertEqual(ids[(critical, False)], self.risks[1].ids)

    def test_impact_probability_matrix(self):
        impact = self.env.ref('grcbit_risk_management.impact_level_5')
        probability = self.env.ref('grcbit_risk_management.probability_level_5')
        dashboard = self.env['risk.factor'].get_executive_risk_dashboard
        matrix = dashboard(classification_id=self.classification.id)['matrix']
        self.assertEqual(len(matrix['cells']), len(matrix['impacts']) * len(matrix['probabilities']))
        cells = {(cell['impact_id'], cell['probability_id']): cell for cell in matrix['cells']}
        cell = cells[(impact.id, probability.id)]
        self.assertEqual(sorted(cell['risk_ids']), sorted(self.risks[:2].ids))
        self.assertEqual(cell['level_id'], self.env.ref('grcbit_risk_management.risk_level_5').id)
        self.assertEqual(sum(len(item['risk_ids']) for item in matrix['cells']), 2)
        # An archived level is kept only while a counted risk still uses it.
        impact.active = False
        matrix = dashboard(classification_id=self.classification.id)['matrix']
        self.assertIn(impact.id, [item['id'] for item in matrix['impacts']])
        self.risks[:2].write({'active': False})
        matrix = dashboard(classification_id=self.classification.id)['matrix']
        self.assertNotIn(impact.id, [item['id'] for item in matrix['impacts']])

    def test_risk_viewer_can_read_dashboard_data(self):
        user = new_test_user(
            self.env, login='risk_dashboard_viewer',
            groups='base.group_user,grcbit_base.group_risk_management',
        )
        data = self.env['risk.factor'].with_user(user).get_executive_risk_dashboard(
            classification_id=self.classification.id,
        )
        self.assertEqual(data['total'], 2)

    def test_draft_and_review_risks_are_excluded(self):
        self.risks[1].write({'state': 'review'})
        self.assertEqual(self.env['risk.factor'].get_executive_risk_dashboard(
            classification_id=self.classification.id,
        )['total'], 1)

    def test_combined_filters_and_invalid_filter(self):
        dashboard = self.env['risk.factor'].get_executive_risk_dashboard
        data = dashboard(classification_id=self.classification.id,
                         assessment_type='process', company_risk_id=self.company_risk.id)
        self.assertEqual(data['total'], 1)
        self.assertEqual([row['risk_ids'] for row in data['counts']], [self.risks[1].ids])
        self.assertEqual(dashboard(company_risk_id=self.company_risk.id, assessment_type='vendor')['total'], 0)
        with self.assertRaises(ValidationError):
            dashboard(assessment_type='invalid')

    def test_archived_risks_excluded_even_with_active_test_disabled(self):
        dashboard = self.env['risk.factor'].with_context(active_test=False).get_executive_risk_dashboard
        self.assertEqual(dashboard(company_risk_id=self.company_risk.id, assessment_type='vendor')['total'], 0)

    def test_record_rules_limit_dashboard_counts(self):
        user = new_test_user(
            self.env, login='dashboard_guest',
            groups='base.group_user,grcbit_base.group_grc_auditor',
        )
        self.env['ir.rule'].create({
            'name': 'Dashboard test risk restriction',
            'model_id': self.env['ir.model']._get_id('risk.factor'),
            'domain_force': repr([('id', '=', self.risks[0].id)]),
            'groups': [Command.link(self.env.ref('grcbit_base.group_grc_auditor').id)],
        })
        data = self.env['risk.factor'].with_user(user).get_executive_risk_dashboard(
            company_risk_id=self.company_risk.id,
        )
        self.assertEqual(data['total'], 1)
