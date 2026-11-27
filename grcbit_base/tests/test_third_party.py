from odoo.tests import TransactionCase
from lxml import etree


class TestThirdParty(TransactionCase):
    def test_vendor_contact_details(self):
        vendor = self.env['third.party'].create({
            'name': 'Contact details vendor',
            'description': 'Vendor description',
            'website': 'https://example.com',
            'point_of_contact': 'Vendor contact',
        })
        vendor.invalidate_recordset(['website', 'point_of_contact'])
        self.assertEqual(vendor.website, 'https://example.com')
        self.assertEqual(vendor.point_of_contact, 'Vendor contact')

    def test_vendor_labels_in_english_and_spanish(self):
        for lang in ('es_ES', 'es_MX'):
            self.env['res.lang']._activate_lang(lang)
        self.env['ir.module.module']._get('grcbit_base')._update_translations(
            ['es_ES', 'es_MX'], overwrite=True,
        )
        for lang, name, contact in (
            ('en_US', 'Name', 'Vendor Email'),
            ('es_ES', 'Nombre', 'Correo Proveedor'),
            ('es_MX', 'Nombre', 'Correo Proveedor'),
        ):
            labels = self.env['third.party'].with_context(lang=lang).fields_get(['name', 'point_of_contact'])
            self.assertEqual(labels['name']['string'], name)
            self.assertEqual(labels['point_of_contact']['string'], contact)

    def test_physical_location_contact_is_user(self):
        employee = self.env.user
        location = self.env['physical.location'].create({
            'name': 'Office', 'description': 'Office location', 'point_of_contact': employee.id,
        })
        self.assertEqual(location.point_of_contact, employee)
        arch = etree.fromstring(self.env.ref('grcbit_base.physical_location_form').arch_db)
        self.assertTrue(arch.xpath("//field[@name='point_of_contact']"))
        self.assertTrue(arch.xpath("//field[@name='legacy_point_of_contact']"))

    def test_physical_location_list_hides_contact(self):
        arch = etree.fromstring(self.env['physical.location'].get_view(
            self.env.ref('grcbit_base.physical_location_view').id, 'list',
        )['arch'])
        self.assertEqual(arch.xpath("//list/field/@name"), ['name', 'description'])
