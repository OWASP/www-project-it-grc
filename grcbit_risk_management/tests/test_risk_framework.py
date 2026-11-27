from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase


class TestRiskFramework(TransactionCase):
    def test_risk_quantification_and_level_values_must_be_nonnegative(self):
        risk = self.env["risk.factor"].create({
            "name": "Nonnegative validation test",
            "consequence": "Consequence",
            "impact_level_id": self.env.ref("grcbit_risk_management.impact_level_1").id,
            "probability_level_id": self.env.ref("grcbit_risk_management.probability_level_1").id,
            "responsible": self.env.user.id,
            "quantification": 0,
        })
        self.assertEqual(risk.quantification, 0)
        with self.assertRaisesRegex(ValidationError, "Quantification cannot be negative"):
            risk.quantification = -1
        with self.assertRaisesRegex(ValidationError, "Impact Level Value cannot be negative"):
            self.env.ref("grcbit_risk_management.impact_level_1").value = -1

    def test_levels_and_all_combinations(self):
        definitions = {
            'impact.level': ['Insignificant', 'Minor', 'Moderate', 'Major', 'Catastrophic'],
            'probability.level': ['Rare', 'Unlikely', 'Possible', 'Likely', 'Almost Certain'],
            'risk.level': ['Low', 'Medium', 'Moderate', 'High', 'Critical'],
        }
        for model, names in definitions.items():
            levels = self.env[model].search([], order='value')
            self.assertEqual(levels.mapped('name'), names)
            self.assertEqual(levels.mapped('value'), [1, 2, 3, 4, 5])
        levels = self.env['risk.level'].search([], order='value')
        self.assertEqual(
            [(level.min_score, level.max_score) for level in levels],
            [(1, 4), (5, 9), (10, 12), (15, 16), (20, 25)],
        )
        combinations = self.env['inherent.risk.level'].search([])
        self.assertEqual(len(combinations), 25)
        seen = set()
        for combination in combinations:
            pair = (combination.probability_level_id.value, combination.impact_level_id.value)
            self.assertNotIn(pair, seen)
            seen.add(pair)
            score = pair[0] * pair[1]
            expected = 1 if score <= 4 else 2 if score <= 9 else 3 if score <= 12 else 4 if score <= 16 else 5
            self.assertEqual(combination.score, score)
            self.assertEqual(combination.risk_level_id.value, expected)

    def test_risk_factor_uses_combination_on_create_and_update(self):
        risk = self.env['risk.factor'].create({
            'name': 'Risk matrix test',
            'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_5').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_5').id,
            'responsible': self.env.user.id,
            'quantification': 1,
        })
        self.assertEqual(risk.inherent_risk, 'Critical')
        self.assertEqual(risk.inherent_risk_value, 5)
        risk.impact_level_id = self.env.ref('grcbit_risk_management.impact_level_2')
        self.assertEqual(risk.inherent_risk, 'Moderate')
        self.assertEqual(risk.inherent_risk_value, 3)

    def test_archived_combinations_do_not_affect_risk(self):
        impact = self.env.ref('grcbit_risk_management.impact_level_3')
        probability = self.env.ref('grcbit_risk_management.probability_level_3')
        self.env['inherent.risk.level'].create({
            'impact_level_id': impact.id,
            'probability_level_id': probability.id,
            'risk_level_id': self.env.ref('grcbit_risk_management.risk_level_5').id,
            'description': 'Old mapping',
            'active': False,
        })
        risk = self.env['risk.factor'].with_context(active_test=False).create({
            'name': 'Archived mapping test',
            'consequence': 'Consequence',
            'impact_level_id': impact.id,
            'probability_level_id': probability.id,
            'responsible': self.env.user.id,
            'quantification': 1,
        })
        self.assertEqual(risk.inherent_risk, 'Medium')
