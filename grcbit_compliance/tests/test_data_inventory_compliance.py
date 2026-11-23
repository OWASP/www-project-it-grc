from ast import literal_eval

from lxml import etree

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase


class TestDataInventoryCompliance(TransactionCase):
    def test_compliance_version_required(self):
        links = self.env['data.inventory.compliance.version']
        for values in ({}, {'description': 'Description only'}):
            with self.subTest(values=values), self.assertRaises(ValidationError), self.env.cr.savepoint():
                links.create(values)

        version = self.env['compliance.version'].create({
            'name': 'Required version test', 'is_applicable': True,
        })
        link = links.create({'compliance_version_id': version.id})
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            link.write({'compliance_version_id': False})
        self.assertEqual(link.compliance_version_id, version)
        defaulted = links.with_context(default_compliance_version_id=version.id).create({})
        self.assertEqual(defaulted.compliance_version_id, version)
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            links.create([{'compliance_version_id': version.id}, {'description': 'Missing version'}])

    def test_inventory_relation(self):
        inventory = self.env['data.inventory'].create({
            'name': 'Compliance test data inventory',
            'description': 'Inventory description',
            'data_classification_id': self.env.ref('grcbit_base.data_classification_public').id,
        })
        version = self.env['compliance.version'].create({
            'name': 'Inventory relation version', 'is_applicable': True,
        })
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            inventory.write({'data_inventory_compliance_version_ids': [Command.create({
                'description': 'No version',
            })]})
        self.assertFalse(inventory.data_inventory_compliance_version_ids)
        inventory.write({'data_inventory_compliance_version_ids': [Command.create({
            'compliance_version_id': version.id, 'description': 'Valid link',
        })]})
        self.assertEqual(inventory.data_inventory_compliance_version_ids.compliance_version_id, version)

    def test_applicable_versions_in_inventory_views(self):
        versions = self.env['compliance.version']
        applicable, not_applicable = versions.create([
            {'name': 'Applicable inventory version', 'is_applicable': True},
            {'name': 'Non-applicable inventory version', 'is_applicable': False},
        ])
        field = self.env['data.inventory.compliance.version'].fields_get(['compliance_version_id'])[
            'compliance_version_id'
        ]
        self.assertTrue(field['required'])
        domain = literal_eval(field['domain']) if isinstance(field['domain'], str) else field['domain']
        self.assertIn(applicable, versions.search(domain))
        self.assertNotIn(not_applicable, versions.search(domain))

        view = self.env['data.inventory'].get_view(
            self.env.ref('grcbit_base.data_inventory_form').id, 'form'
        )
        arch = etree.fromstring(view['arch'])
        fields = arch.xpath(
            "//field[@name='data_inventory_compliance_version_ids']"
            "/*[self::list or self::form]/field[@name='compliance_version_id']"
        )
        self.assertEqual(len(fields), 2)

        link = self.env['data.inventory.compliance.version'].create({
            'compliance_version_id': applicable.id,
        })
        applicable.is_applicable = False
        self.assertEqual(link.compliance_version_id, applicable)
