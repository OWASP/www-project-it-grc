import importlib.util
import json
from pathlib import Path

from lxml import etree
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase


def _migration(stage):
    path = (Path(__file__).resolve().parents[1] / 'migrations' /
            '19.0.2.16.0' / f'{stage}-migration.py')
    spec = importlib.util.spec_from_file_location(f'risk_cve_{stage}_migration', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.migrate


class TestConsolidatedRisk(TransactionCase):
    def test_upgrade_replaces_legacy_cve_views_before_validation(self):
        view = self.env.ref('grcbit_risk_management.cve_formview_inh')
        parent = self.env.ref('grcbit_risk_management.risk_factor_form')
        new_arch = view.arch_db
        child = self.env['ir.ui.view'].create({
            'name': 'Legacy CVSS button',
            'model': 'risk.factor',
            'inherit_id': view.id,
            'arch_db': (
                '<xpath expr="//field[@name=\'common_vulnerability_exposure_ids\']'
                '/list/field[@name=\'cveId\']" position="before"><field name="name"/></xpath>'
            ),
        })
        self.env['ir.model.data'].create({
            'module': 'grcbit_risk_management',
            'name': 'cve_list_cvss_calculator_button',
            'model': 'ir.ui.view',
            'res_id': child.id,
        })
        self.env.flush_all()
        for record, arch in (
            (view, new_arch.replace('name="cveId"', 'name="cve_id"')),
            (child, child.arch_db.replace("name='cveId'", "name='cve_id'")),
        ):
            self.env.cr.execute(
                'UPDATE ir_ui_view SET arch_db = %s::jsonb WHERE id = %s',
                (json.dumps({'en_US': arch}), record.id),
            )
        self.env.invalidate_all()
        self.env.registry.clear_cache('templates')
        with self.assertRaises(ValidationError):
            parent._check_xml()

        _migration('pre')(self.env.cr, '19.0.2.14.0')
        self.env.invalidate_all()
        self.env.registry.clear_cache('templates')
        self.assertFalse(view.active)
        self.assertFalse(child.active)
        parent._check_xml()
        view.write({'arch_db': new_arch})
        _migration('post')(self.env.cr, '19.0.2.14.0')
        self.assertTrue(view.active)
        self.assertFalse(child.exists())
        parent._check_xml()

    def test_upgrade_preserves_inactive_cve_view(self):
        view = self.env.ref('grcbit_risk_management.cve_formview_inh')
        view.write({'active': False})
        _migration('pre')(self.env.cr, '19.0.2.15.0')
        _migration('post')(self.env.cr, '19.0.2.15.0')
        self.env.invalidate_all()
        self.assertFalse(view.active)

    def test_threat_vulnerability_and_cvss_on_risk_factor(self):
        risk = self.env['risk.factor'].create({
            'name': 'Test risk',
            'consequence': 'Consequence',
            'impact_level_id': self.env['impact.level'].search([], limit=1).id,
            'probability_level_id': self.env['probability.level'].search([], limit=1).id,
            'responsible': self.env['hr.employee'].create({'name': 'Test owner'}).id,
            'quantification': 1,
            'risk_assessment_type': 'it_system',
        })
        inventory = self.env['it.inventory'].create({
            'name': 'Risk test system',
            'description': 'Risk test system',
            'environment': self.env.ref('grcbit_base.it_environment_production').id,
        })
        cve = self.env['common.vulnerability.exposure'].create({
            'cveId': 'CVE-2026-0001',
            'it_inventory_id': inventory.id,
        })
        risk.common_vulnerability_exposure_ids = [(4, cve.id)]
        self.assertIn(cve, risk.common_vulnerability_exposure_ids)
        self.assertEqual(
            self.env['risk.factor']._fields['common_vulnerability_exposure_ids'].type,
            'many2many',
        )
        self.assertNotIn('risk.factor.vulnerability.management', self.env)
        action = cve.action_open_cve()
        self.assertEqual(action['res_model'], 'common.vulnerability.exposure')
        self.assertEqual(action['res_id'], cve.id)
        wizard = self.env['cvss.calculator'].with_context(
            active_model='risk.factor', active_id=risk.id,
        ).create({
            'version': '3.1',
            'confidentiality': 'high', 'integrity': 'high', 'availability': 'high',
        })
        wizard.action_next()
        wizard.accept_done()
        self.assertGreater(risk.score, 0)
        self.assertEqual(risk.vector, wizard.vector)
        self.assertTrue(self.env.ref('grcbit_risk_management.cvss_calculator_action'))
        risk_view = etree.fromstring(
            self.env.ref('grcbit_risk_management.cve_formview_inh').arch_db
        )
        self.assertTrue(risk_view.xpath(
            "//field[@name='common_vulnerability_exposure_ids']/list/"
            "button[@name='action_open_cve' and @type='object']"
        ))
