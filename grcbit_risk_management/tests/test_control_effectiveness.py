from odoo.tests import TransactionCase, new_test_user


class TestControlEffectiveness(TransactionCase):
    def test_returning_risks_to_draft_resets_linked_controls_and_residual(self):
        if not self.env.user.employee_id:
            self.env['hr.employee'].create({'name': 'Reviewer', 'user_id': self.env.uid})
        owner = self.env['hr.employee'].create({'name': 'Risk owner'})
        values = {
            'name': 'Risk', 'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_5').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_5').id,
            'responsible': owner.id, 'quantification': 1,
        }
        first, second, unrelated = self.env['risk.factor'].create([values, values, values])
        (first | second | unrelated).write({'state': 'approved'})
        criteria = self.env.ref('grcbit_risk_management.control_design_criteria_1')
        evaluation = self.env.ref('grcbit_risk_management.control_evaluation_criteria_3')
        control_values = {
            'name': 'Control', 'description': 'Purpose', 'responsible_id': owner.id,
            'control_design_criteria_id': criteria.id, 'control_evaluation_criteria_id': evaluation.id,
        }
        shared = self.env['control.design'].create({
            **control_values, 'risk_factor_id': [(6, 0, (first | unrelated).ids)],
        })
        archived = self.env['control.design'].create({
            **control_values, 'risk_factor_id': [(6, 0, second.ids)],
        })
        other = self.env['control.design'].create({
            **control_values, 'risk_factor_id': [(6, 0, unrelated.ids)],
        })
        (shared | archived | other).action_implemented()
        archived.action_obsolete()
        self.assertTrue(first.residual_risk)
        self.assertTrue(unrelated.residual_risk)
        manager = new_test_user(
            self.env, login='risk_reset_manager',
            groups='base.group_user,grcbit_base.group_risk_contributor,grcbit_base.group_control_contributor',
        )
        (first | second).with_user(manager).write({'state': 'draft'})
        self.assertEqual((shared.state, archived.state, other.state), ('design', 'design', 'implemented'))
        self.assertTrue(archived.active)
        self.assertFalse(shared.control_evaluation_criteria_id)
        self.assertFalse(first.residual_risk)
        self.assertFalse(second.residual_risk)
        self.assertTrue(unrelated.residual_risk)
        self.assertEqual(unrelated.residual_risk, unrelated._get_residual_risk())

    def test_both_criteria_models_load_five_shared_ratings(self):
        names = ['Ineffective', 'Weak', 'Adequate', 'Strong', 'Optimal']
        for model in ('control.design.criteria', 'control.evaluation.criteria'):
            criteria = self.env[model].search([], order='level')
            self.assertEqual(criteria.mapped('level'), [1, 2, 3, 4, 5])
            self.assertEqual(criteria.mapped('name'), names)
            self.assertTrue(all(criteria.mapped('description')))

    def test_residual_matrix_matches_all_supplied_combinations(self):
        expected = {
            5: [5, 5, 4, 3, 2],
            4: [4, 4, 3, 2, 1],
            3: [3, 3, 2, 1, 1],
            2: [2, 2, 1, 1, 1],
            1: [1, 1, 1, 1, 1],
        }
        combinations = self.env['residual.risk.level'].search([])
        self.assertEqual(len(combinations), 25)
        for inherent, row in expected.items():
            for effectiveness, residual in enumerate(row, 1):
                record = combinations.filtered(
                    lambda item:
                    item.inherent_risk_level_id.value == inherent
                    and item.control_evaluation_criteria_id.level == effectiveness
                )
                with self.subTest(inherent=inherent, effectiveness=effectiveness):
                    self.assertEqual(len(record), 1)
                    self.assertEqual(record.residual_risk_level_id.value, residual)

    def test_controls_recalculate_residual_with_conservative_tie_break(self):
        if not self.env.user.employee_id:
            self.env['hr.employee'].create({'name': 'Reviewer', 'user_id': self.env.uid})
        risk = self.env['risk.factor'].create({
            'name': 'Effectiveness aggregation test',
            'consequence': 'Consequence',
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_5').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_5').id,
            'responsible': self.env['hr.employee'].create({'name': 'Risk owner'}).id,
            'quantification': 1,
        })
        criteria = self.env['control.design.criteria'].search([], order='level', limit=1)
        evaluations = self.env['control.evaluation.criteria'].search([], order='level')
        types = self.env['control.type'].create({
            'name': 'Test control type',
            'description': 'Test',
        })
        properties = self.env['security.property'].create({
            'name': 'Test property',
            'description': 'Test',
        })
        concepts = self.env['cybersecurity.concept'].create({
            'name': 'Test concept',
            'description': 'Test',
        })
        capabilities = self.env['operational.capability'].search([], limit=1)
        if not capabilities:
            capabilities = self.env['operational.capability'].create({
                'name': 'Test capability',
                'description': 'Test',
            })
        domains = self.env['security.domain'].create({
            'name': 'Test domain',
            'description': 'Test',
        })
        classification = {}
        if 'control_type_id' in self.env['control.design']._fields:
            classification = {
                'control_type_id': [(6, 0, types.ids)],
                'security_property_id': [(6, 0, properties.ids)],
                'cybersecurity_concept_id': [(6, 0, concepts.ids)],
                'operational_capability_id': [(6, 0, capabilities.ids)],
                'security_domain_id': [(6, 0, domains.ids)],
            }
        controls = self.env['control.design'].create([
            {
                'name': f'Test control {level}',
                'description': 'Test',
                'responsible_id': risk.responsible.id,
                'risk_factor_id': [(6, 0, risk.ids)],
                **classification,
                'control_design_criteria_id': criteria.id,
                'control_evaluation_criteria_id': evaluations.filtered(
                    lambda item: item.level == level
                ).id,
            }
            for level in (2, 4, 4)
        ])
        for control in controls:
            control.action_implemented()

        self.assertEqual([control.control_evaluation_criteria_id.level for control in controls], [2, 4, 4])
        self.assertEqual(controls.mapped('state'), ['implemented', 'implemented', 'implemented'])
        self.assertEqual(risk.inherent_risk, 'Critical')
        self.assertEqual(risk._get_residual_risk(), 'Moderate')
        self.assertEqual(risk.residual_risk, 'Moderate')
        controls[1].write({'control_evaluation_criteria_id': evaluations.filtered(
            lambda item: item.level == 2
        ).id})
        self.assertEqual(risk.residual_risk, 'Critical')
        controls[0].write({'state': 'in_progress'})
        self.assertEqual(risk.residual_risk, 'Critical')
        controls[1].write({'state': 'in_progress'})
        self.assertEqual(risk.residual_risk, 'Moderate')
        risk.write({
            'impact_level_id': self.env.ref('grcbit_risk_management.impact_level_4').id,
            'probability_level_id': self.env.ref('grcbit_risk_management.probability_level_4').id,
        })
        self.assertEqual(risk.inherent_risk, 'High')
        self.assertEqual(risk.residual_risk, 'Medium')
        self.env['res.lang']._activate_lang('es_ES')
        self.env['ir.module.module']._get('grcbit_risk_management')._update_translations(['es_ES'])
        spanish_risk = risk.with_context(lang='es_ES')
        controls[2].with_context(lang='es_ES').write({
            'control_evaluation_criteria_id': evaluations.filtered(lambda item: item.level == 3).id,
        })
        self.assertEqual(spanish_risk.inherent_risk, 'High')
        self.assertEqual(spanish_risk.residual_risk, 'Moderate')
        self.assertEqual(spanish_risk.inherent_risk_display, 'Alto')
        self.assertEqual(spanish_risk.residual_risk_display, 'Moderado')
        self.assertEqual((spanish_risk.inherent_risk_value, spanish_risk.residual_risk_value), (4, 3))
