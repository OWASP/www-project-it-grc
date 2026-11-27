from unittest.mock import patch

from lxml import etree

from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, TransactionCase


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

    def test_inventory_user_quantity_must_be_nonnegative(self):
        with self.assertRaisesRegex(ValidationError, "User Quantity cannot be negative"):
            self.system.users_qty = -1
        self.system.users_qty = 0
        self.assertEqual(self.system.users_qty, 0)

    def test_color_fields_must_be_nonnegative(self):
        with self.assertRaisesRegex(ValidationError, "Color cannot be negative"):
            self.component.color = -1
        with self.assertRaisesRegex(ValidationError, "Color cannot be negative"):
            self.env["it_inventory.tcp_ports.grc"].create({
                "it_inventory_id": self.system.id, "color": -1,
            })

    def test_assigned_port_exposes_catalog_description(self):
        port = self.env['it_inventory.tcp_ports.grc'].create({
            'it_inventory_component_id': self.component.id,
            'tcp_ports_id': self.tcp_port.id,
        })
        self.assertEqual(port.tcp_port_description, 'Port test description')

    def test_edit_component_port_from_component_form(self):
        port = self.env['it_inventory.tcp_ports.grc'].create({
            'it_inventory_component_id': self.component.id,
            'tcp_ports_id': self.tcp_port.id,
        })
        with Form(self.component, view='grcbit_base.it_inventory_component_form') as component:
            with component.tcp_inventory_ids.edit(0) as port_form:
                port_form.business_justification = 'Remote administration'
                port_form.is_open = False
        self.assertEqual(port.business_justification, 'Remote administration')
        self.assertFalse(port.is_open)

    def test_component_port_views_expose_editable_details(self):
        arch = etree.fromstring(self.env.ref('grcbit_base.it_inventory_form').arch_db)
        component_list = arch.xpath("//page[@name='it_component']/field[@name='it_component_ids']/list")[0]
        self.assertEqual(component_list.get('open_form_view'), '1')
        self.assertEqual(
            component_list.xpath("./field[@name='it_component_id']/@required"), ['1'],
        )
        component_form = arch.xpath(
            "//page[@name='it_component']/field[@name='it_component_ids']/form"
        )[0]
        self.assertEqual(
            component_form.xpath(".//field[@name='it_component_id']/@required"), ['1'],
        )
        lists = arch.xpath("//field[@name='it_component_ids']/form/field[@name='tcp_inventory_ids']/list")
        self.assertEqual(len(lists), 1)
        self.assertEqual(lists[0].get('editable'), 'bottom')
        for field in ('tcp_ports_id', 'business_justification', 'is_open'):
            self.assertEqual(len(lists[0].xpath("./field[@name='%s' and not(@readonly)]" % field)), 1)
        unassigned = arch.xpath("//page[@name='it_component']/field[@name='tcp_inventory_ids']")[0]
        self.assertEqual(unassigned.get('invisible'), 'not tcp_inventory_ids')
        self.assertFalse(unassigned.xpath("./list/field[@name='tcp_ports_id' and @readonly]"))
        for view_id in ('it_inventory_component_form', 'it_inventory_tcp_port_form'):
            component_arch = etree.fromstring(self.env.ref('grcbit_base.' + view_id).arch_db)
            for field in ('business_justification', 'is_open'):
                self.assertTrue(component_arch.xpath("//field[@name='%s' and not(@readonly)]" % field))

    def test_inventory_form_layout_and_record_navigation(self):
        forms = (
            ('it_inventory_form', ('name', 'description'), ('environment', 'responsible', 'users_qty')),
            ('data_inventory_form', ('name', 'description'), ('data_classification_id', 'owner')),
        )
        for view_name, left, right in forms:
            with self.subTest(view=view_name):
                arch = etree.fromstring(self.env.ref('grcbit_base.' + view_name).arch_db)
                groups = arch.xpath('/form/sheet/group/group')
                self.assertEqual(len(groups), 2)
                self.assertEqual(groups[0].xpath('./field/@name'), list(left))
                self.assertEqual(groups[1].xpath('./field/@name'), list(right))

        arch = etree.fromstring(self.env.ref('grcbit_base.data_inventory_form').arch_db)
        for page, field in (
            ('business_process', 'business_process_id'),
            ('it_inventory', 'it_inventory_id'),
            ('third_party', 'third_party_id'),
        ):
            with self.subTest(page=page):
                lists = arch.xpath("//page[@name='%s']/field/list" % page)
                self.assertEqual(len(lists), 1)
                self.assertEqual(lists[0].get('editable'), 'bottom')
                self.assertNotEqual(lists[0].get('open_form_view'), '1')
                self.assertEqual(lists[0].xpath("./field[@name='%s']/@required" % field), ['1'])
                buttons = lists[0].xpath("./button[@name='action_open_related_record' and @type='object']")
                self.assertEqual(len(buttons), 1)
                self.assertEqual(buttons[0].get('invisible'), 'not ' + field)
                embedded_form = arch.xpath(
                    "//page[@name='%s']/field/form//field[@name='%s']" % (page, field)
                )
                self.assertEqual(len(embedded_form), 1)
                self.assertEqual(embedded_form[0].get('required'), '1')
        security_list = arch.xpath("//page[@name='security_requirement']/field/list")[0]
        self.assertEqual(security_list.get('editable'), 'bottom')
        self.assertEqual(security_list.xpath("./field[@name='security_requirement']/@required"), ['1'])
        security_form = arch.xpath(
            "//page[@name='security_requirement']/field/form//field[@name='security_requirement']"
        )
        self.assertEqual(len(security_form), 1)
        self.assertEqual(security_form[0].get('required'), '1')
        self.assertEqual(security_list.get('open_form_view'), '1')

    def test_data_asset_related_record_navigation(self):
        process = self.env['business.process'].create({'process_name': 'Navigation process'})
        vendor = self.env['third.party'].create({
            'name': 'Navigation vendor', 'description': 'Vendor description',
        })
        cases = (
            ('data.inventory.business.process', 'business_process_id', process),
            ('data.inventory.it.inventory', 'it_inventory_id', self.system),
            ('data.inventory.third.party', 'third_party_id', vendor),
        )
        for model, field, target in cases:
            with self.subTest(model=model):
                link = self.env[model].create({field: target.id})
                action = link.action_open_related_record()
                self.assertEqual(action['type'], 'ir.actions.act_window')
                self.assertEqual(action['res_model'], target._name)
                self.assertEqual(action['res_id'], target.id)
                self.assertEqual(action['views'], [(False, 'form')])
                self.assertEqual(action['target'], 'current')
                link[field] = False
                with self.assertRaises(UserError):
                    link.action_open_related_record()

    def test_data_inventory_vendor_labels(self):
        arch = etree.fromstring(self.env.ref('grcbit_base.data_inventory_form').arch_db)
        page = arch.xpath("//page[@name='third_party']")[0]
        self.assertEqual(page.get('string'), 'Vendor')
        fields = page.xpath(".//field[@name='third_party_id']")
        self.assertEqual(len(fields), 2)
        self.assertTrue(all(field.get('string') == 'Vendor' for field in fields))

    def test_data_asset_relations_without_recovery_objectives(self):
        attachment = self.env['ir.attachment'].create({
            'name': 'Asset evidence',
            'datas': 'dGVzdA==',
        })
        asset = self.env['data.inventory'].create({
            'name': 'Asset with linked records',
            'description': 'Asset description',
            'data_classification_id': self.env.ref('grcbit_base.data_classification_public').id,
            'attachment': [(6, 0, [attachment.id])],
        })
        process = self.env['business.process'].create({'process_name': 'Linked process'})
        process_link = self.env['data.inventory.business.process'].create({
            'data_inventory_id': asset.id,
            'business_process_id': process.id,
            'description': 'Process relationship',
        })
        system_link = self.env['data.inventory.it.inventory'].create({
            'data_inventory_id': asset.id,
            'it_inventory_id': self.system.id,
            'description': 'System relationship',
        })
        self.assertIn(process_link, asset.data_inventory_business_process_ids)
        self.assertIn(system_link, asset.data_inventory_it_inventory_ids)
        self.assertEqual(process_link.description, 'Process relationship')
        self.assertEqual(system_link.description, 'System relationship')

    def test_data_inventory_physical_locations(self):
        location = self.env['physical.location'].create({
            'name': 'Asset location', 'description': 'Office',
        })
        asset = self.env['data.inventory'].create({
            'name': 'Located data',
            'description': 'Data',
            'data_classification_id': self.env.ref('grcbit_base.data_classification_public').id,
            'physical_location_ids': [(4, location.id)],
        })
        self.assertEqual(asset.physical_location_ids, location)
        arch = etree.fromstring(self.env.ref('grcbit_base.data_inventory_form').arch_db)
        self.assertEqual(
            arch.xpath("//page[@name='third_party']/following-sibling::page[1]/@name"),
            ['physical_locations'],
        )
        list_view = arch.xpath("//page[@name='physical_locations']/field[@name='data_inventory_physical_location_ids']/list")[0]
        self.assertEqual(list_view.xpath("./field/@name"), ['physical_location_id', 'description'])
        self.assertEqual(
            list_view.xpath("./button[@type='object']/@name"), ['action_open_related_record'],
        )
        link = asset.data_inventory_physical_location_ids
        link.description = 'Relationship description'
        self.assertEqual(location.description, 'Office')
        action = link.action_open_related_record()
        self.assertEqual(action['res_model'], 'physical.location')
        self.assertEqual(action['res_id'], location.id)
        self.assertEqual(action['views'], [(False, 'form')])
        self.assertEqual(action['target'], 'current')
        second = self.env['physical.location'].create({'name': 'Second site', 'description': 'Site'})
        asset.write({'physical_location_ids': [(4, second.id)]})
        self.assertEqual(set(asset.data_inventory_physical_location_ids.mapped('physical_location_id').ids),
                         {location.id, second.id})
        asset.write({'physical_location_ids': [(3, second.id)]})
        self.assertEqual(asset.physical_location_ids, location)
        self.assertEqual(asset.data_inventory_physical_location_ids.description, 'Relationship description')
        self.assertTrue(second.exists())
        second_asset = self.env['data.inventory'].create({
            'name': 'Second data asset', 'description': 'Data',
            'data_classification_id': self.env.ref('grcbit_base.data_classification_public').id,
        })
        second_link = self.env['data.inventory.physical.location'].create({
            'data_inventory_id': second_asset.id, 'physical_location_id': location.id,
            'description': 'Other relationship',
        })
        self.assertEqual(second_asset.physical_location_ids, location)
        self.assertEqual(link.description, 'Relationship description')
        second_link.unlink()
        self.assertFalse(second_asset.physical_location_ids)
        self.assertTrue(location.exists())

    def test_edit_physical_location_relationship_from_asset_form(self):
        location, other = self.env['physical.location'].create([
            {'name': 'Relationship site', 'description': 'Shared location'},
            {'name': 'Replacement site', 'description': 'Replacement location'},
        ])
        asset = self.env['data.inventory'].create({
            'name': 'Relationship asset', 'description': 'Data',
            'data_classification_id': self.env.ref('grcbit_base.data_classification_public').id,
        })
        with Form(asset, view='grcbit_base.data_inventory_form') as form:
            with form.data_inventory_physical_location_ids.new() as association:
                association.physical_location_id = location
                association.description = 'Per asset description'
        self.assertEqual(asset.physical_location_ids, location)
        link = asset.data_inventory_physical_location_ids
        self.assertEqual(link.description, 'Per asset description')
        link.physical_location_id = other
        self.assertEqual(asset.physical_location_ids, other)
        self.assertTrue(location.exists())
        self.assertEqual(link.description, 'Per asset description')

    def test_data_inventory_physical_location_labels_are_translated(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_base')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang in ('es_ES', 'es_MX'):
            view = self.env.ref('grcbit_base.data_inventory_form').with_context(lang=lang)
            arch = etree.fromstring(view.arch_db)
            self.assertEqual(
                self.env['data.inventory.physical.location'].with_context(lang=lang)
                    .fields_get(['physical_location_id'])['physical_location_id']['string'],
                'Ubicación Física',
            )
            self.assertEqual(
                arch.xpath("//page[@name='physical_locations']//button/@string"),
                ['Abrir Ubicación Física'],
            )

    def test_data_classification_colors_render_on_name_and_inventory_relation(self):
        seeded_classification = self.env.ref('grcbit_base.data_classification_public')
        classifications = self.env['data.classification'].create([
            {'name': f'Color test classification {i}', 'description': 'Classification'}
            for i in range(12)
        ])
        classification = classifications[0]
        self.assertEqual(len(set(classifications.mapped('color'))), len(classifications))
        self.assertEqual(seeded_classification.color, seeded_classification.id)
        self.assertNotIn(seeded_classification.color, classifications.mapped('color'))
        attachment = self.env['ir.attachment'].create({
            'name': 'Color test evidence',
            'datas': 'dGVzdA==',
        })
        inventory = self.env['data.inventory'].create({
            'name': 'Color test asset',
            'description': 'Asset description',
            'data_classification_id': classification.id,
            'attachment': [(6, 0, [attachment.id])],
        })
        self.assertEqual(inventory.data_classification_color, classification.color)

        classification_list = etree.fromstring(
            self.env.ref('grcbit_base.data_classification_view').arch_db
        )
        name_field = classification_list.xpath("//field[@name='name']")[0]
        self.assertEqual(name_field.get('widget'), 'data_classification_badge')
        self.assertEqual(classification_list.xpath("//field[@name='color']")[0].get('column_invisible'), '1')
        inventory_list = etree.fromstring(self.env.ref('grcbit_base.data_inventory_view').arch_db)
        self.assertEqual(inventory_list.xpath("//field[@name='data_classification_color']")[0].get('column_invisible'), '1')

        inventory_form = etree.fromstring(
            self.env.ref('grcbit_base.data_inventory_form').arch_db
        )
        classification_field = inventory_form.xpath(
            "//field[@name='data_classification_id']"
        )[0]
        self.assertEqual(classification_field.get('widget'), 'data_classification_many2one')
        for model in ('data.inventory', 'data.inventory.business.process', 'data.inventory.it.inventory'):
            self.assertFalse(any(name.startswith(('rto_', 'rpo_')) for name in self.env[model]._fields))
        arch = etree.fromstring(self.env.ref('grcbit_base.data_inventory_form').arch_db)
        self.assertFalse(arch.xpath("//field[starts-with(@name, 'rto_') or starts-with(@name, 'rpo_')]"))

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

    def test_edit_and_assign_legacy_port(self):
        other_port = self.env['tcp.ports'].create({'name': 'Updated legacy port'})
        port = self.env['it_inventory.tcp_ports.grc'].create({
            'it_inventory_id': self.system.id,
            'tcp_ports_id': self.tcp_port.id,
        })
        port.write({
            'tcp_ports_id': other_port.id,
            'business_justification': 'Updated justification',
            'is_open': False,
            'it_inventory_component_id': self.component.id,
        })
        self.assertEqual(port.tcp_ports_id, other_port)
        self.assertEqual(port.it_inventory_component_id, self.component)
        self.assertEqual(port.business_justification, 'Updated justification')
        self.assertFalse(port.is_open)
        self.assertFalse(port.it_inventory_id)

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
