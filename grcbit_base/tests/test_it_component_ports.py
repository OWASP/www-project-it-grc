from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase


class TestItComponentPorts(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.system = cls.env['it.inventory'].create({
            'name': 'Port test system',
            'description': 'Test system',
            'environment': cls.env.ref('grcbit_base.it_environment_production').id,
        })
        cls.other_system = cls.env['it.inventory'].create({
            'name': 'Other port test system',
            'description': 'Other system',
            'environment': cls.env.ref('grcbit_base.it_environment_production').id,
        })
        component_type = cls.env['it.components'].create({'name': 'Port test component'})
        cls.component = cls.env['it.inventory.it.component'].create({
            'it_inventory_id': cls.system.id,
            'it_component_id': component_type.id,
        })
        cls.other_component = cls.env['it.inventory.it.component'].create({
            'it_inventory_id': cls.other_system.id,
            'it_component_id': component_type.id,
        })
        cls.tcp_port = cls.env['tcp.ports'].create({
            'name': 'Port test',
            'description': 'Port test description',
        })

    def test_multiple_ports_belong_to_component(self):
        other_port = self.env['tcp.ports'].create({'name': 'Other port test'})
        ports = self.env['it_inventory.tcp_ports.grc'].create([
            {'it_inventory_component_id': self.component.id, 'tcp_ports_id': self.tcp_port.id},
            {'it_inventory_component_id': self.component.id, 'tcp_ports_id': other_port.id},
        ])
        self.assertEqual(self.component.tcp_inventory_ids, ports)
        self.assertFalse(self.system.tcp_inventory_ids)

    def test_assigned_port_exposes_catalog_description(self):
        port = self.env['it_inventory.tcp_ports.grc'].create({
            'it_inventory_component_id': self.component.id,
            'tcp_ports_id': self.tcp_port.id,
        })
        self.assertEqual(port.tcp_port_description, 'Port test description')

    def test_legacy_port_is_assigned_without_losing_details(self):
        port = self.env['it_inventory.tcp_ports.grc'].create({
            'it_inventory_id': self.system.id,
            'tcp_ports_id': self.tcp_port.id,
            'business_justification': 'Legacy justification',
            'is_open': False,
        })
        self.assertIn(port, self.system.tcp_inventory_ids)
        port.write({'it_inventory_component_id': self.component.id})
        self.assertIn(port, self.component.tcp_inventory_ids)
        self.assertNotIn(port, self.system.tcp_inventory_ids)
        self.assertEqual(port.business_justification, 'Legacy justification')
        self.assertFalse(port.is_open)

    def test_legacy_port_cannot_be_assigned_to_another_system(self):
        port = self.env['it_inventory.tcp_ports.grc'].create({
            'it_inventory_id': self.system.id,
            'tcp_ports_id': self.tcp_port.id,
        })
        with self.assertRaises(ValidationError):
            port.write({'it_inventory_component_id': self.other_component.id})
        self.assertIn(port, self.system.tcp_inventory_ids)

    def test_port_cannot_be_unlinked_from_its_parent(self):
        port = self.env['it_inventory.tcp_ports.grc'].create({
            'it_inventory_component_id': self.component.id,
            'tcp_ports_id': self.tcp_port.id,
        })
        with self.assertRaises(ValidationError), self.cr.savepoint():
            port.write({'it_inventory_component_id': False})

    def test_grouping_ports_does_not_modify_catalog(self):
        self.env['it_inventory.tcp_ports.grc'].create([
            {'it_inventory_component_id': self.component.id, 'tcp_ports_id': self.tcp_port.id},
            {'it_inventory_id': self.system.id, 'tcp_ports_id': self.tcp_port.id},
            {'it_inventory_component_id': self.other_component.id, 'tcp_ports_id': self.tcp_port.id},
        ])
        with patch.object(type(self.tcp_port), 'write', side_effect=AssertionError('Grouping modified ports')):
            result = self.env['tcp.ports'].web_read_group([('id', '=', self.tcp_port.id)], ['name'])
        self.assertTrue(result['groups'])

    def test_grouping_asset_catalogs_does_not_modify_records(self):
        records = [
            (self.env['data.classification'].create({
                'name': 'Grouping classification', 'description': 'Description',
            }), 'name'),
            (self.system, 'name'),
            (self.env['third.party'].create({
                'name': 'Grouping vendor', 'description': 'Description',
            }), 'name'),
            (self.env['business.process'].create({
                'process_name': 'Grouping process',
            }), 'process_name'),
            (self.component.it_component_id, 'name'),
        ]
        for record, groupby in records:
            with self.subTest(model=record._name):
                with patch.object(type(record), 'write', side_effect=AssertionError('Grouping modified records')):
                    result = record.web_read_group([('id', '=', record.id)], [groupby])
                self.assertTrue(result['groups'])
