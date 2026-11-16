from ast import literal_eval

from lxml import etree

from odoo import Command
from odoo.tests import TransactionCase


class TestControlDesignCompliance(TransactionCase):
    def test_map_and_unmap_shared_requirements(self):
        employee = self.env['hr.employee'].create({'name': 'Control owner'})
        catalogs = {
            'control_type_id': 'control.type',
            'security_property_id': 'security.property',
            'cybersecurity_concept_id': 'cybersecurity.concept',
            'operational_capability_id': 'operational.capability',
            'security_domain_id': 'security.domain',
        }
        values = {
            'description': 'Control purpose',
            'responsible_id': employee.id,
            **{
                field: [Command.link(self.env[model].create({
                    'name': 'Mapping test',
                    'description': 'Mapping test',
                }).id)]
                for field, model in catalogs.items()
            },
        }
        controls = self.env['control.design'].create([
            dict(values, name='Mapping control 1'),
            dict(values, name='Mapping control 2'),
        ])
        requirements = (
            self.env.ref('grcbit_compliance.control_nist_ai_rmf_1_0_govern_001')
            | self.env.ref('grcbit_compliance.control_nist_ai_rmf_1_0_govern_002')
        )
        controls[0].write({'compliance_control_ids': [Command.set(requirements.ids)]})
        controls[1].write({'compliance_control_ids': [Command.link(requirements[0].id)]})
        self.assertEqual(set(controls[0].compliance_control_ids.ids), set(requirements.ids))
        controls[0].write({'compliance_control_ids': [Command.unlink(requirements[0].id)]})
        self.assertEqual(controls[0].compliance_control_ids, requirements[1])
        self.assertEqual(controls[1].compliance_control_ids, requirements[0])
        self.assertEqual(requirements.exists(), requirements)

        version = requirements[0].compliance_control_objective_id.compliance_version_id
        version.is_applicable = False
        other_version = self.env['compliance.version'].create({'name': 'Applicable test version'})
        self.assertFalse(other_version.is_applicable)
        other_version.is_applicable = True
        objective = self.env['compliance.control.objective'].create({
            'name': 'Applicable test objective',
            'compliance_version_id': other_version.id,
        })
        applicable = self.env['compliance.control'].create({
            'name': 'Applicable test requirement',
            'compliance_control_objective_id': objective.id,
        })
        self.assertFalse(controls[1].applicable_compliance_control_ids)
        controls[1].write({'applicable_compliance_control_ids': [Command.link(applicable.id)]})
        self.assertEqual(controls[1].applicable_compliance_control_ids, applicable)
        self.assertEqual(controls[1].compliance_control_ids, requirements[0] | applicable)
        values = controls[1].web_read({'applicable_compliance_control_ids': {'fields': {'name': {}}}})
        self.assertEqual([row['id'] for row in values[0]['applicable_compliance_control_ids']], applicable.ids)
        controls[1].write({'applicable_compliance_control_ids': [Command.unlink(applicable.id)]})
        self.assertEqual(controls[1].compliance_control_ids, requirements[0])
        version.is_applicable = True
        self.assertEqual(controls[1].applicable_compliance_control_ids, requirements[0])
        version.is_applicable = False
        self.assertFalse(controls[1].applicable_compliance_control_ids)
        self.assertEqual(controls[1].compliance_control_ids, requirements[0])

    def test_form_includes_compliance_tab(self):
        view = self.env['control.design'].get_view(
            self.env.ref('grcbit_risk_management.control_design_form').id, 'form'
        )
        arch = etree.fromstring(view['arch'])
        field = arch.xpath("//page[@name='compliance_requirements']/field[@name='applicable_compliance_control_ids']")
        self.assertEqual(len(field), 1)
        self.assertEqual(field[0].get('readonly'), 'not draft_control')
        domain = literal_eval(field[0].get('domain'))
        version = self.env['compliance.version'].create({'name': 'Domain test version'})
        objective = self.env['compliance.control.objective'].create({
            'name': 'Domain test objective',
            'compliance_version_id': version.id,
        })
        requirement = self.env['compliance.control'].create({
            'name': 'Domain test requirement',
            'compliance_control_objective_id': objective.id,
        })
        unversioned_objective = self.env['compliance.control.objective'].create({
            'name': 'Unversioned test objective',
        })
        unversioned = self.env['compliance.control'].create({
            'name': 'Unversioned test requirement',
            'compliance_control_objective_id': unversioned_objective.id,
        })
        self.assertNotIn(requirement, self.env['compliance.control'].search(domain))
        version.is_applicable = True
        self.assertIn(requirement, self.env['compliance.control'].search(domain))
        self.assertNotIn(unversioned, self.env['compliance.control'].search(domain))

        version_view = self.env['compliance.version'].get_view(
            self.env.ref('grcbit_compliance.compliance_version_form').id, 'form'
        )
        self.assertTrue(etree.fromstring(version_view['arch']).xpath("//field[@name='is_applicable']"))
