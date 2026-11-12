from odoo.tests import TransactionCase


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
