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

    def test_form_includes_compliance_tab(self):
        view = self.env['control.design'].get_view(
            self.env.ref('grcbit_risk_management.control_design_form').id, 'form'
        )
        arch = etree.fromstring(view['arch'])
        field = arch.xpath("//page[@name='compliance_requirements']/field[@name='compliance_control_ids']")
        self.assertEqual(len(field), 1)
        self.assertEqual(field[0].get('readonly'), 'not draft_control')
