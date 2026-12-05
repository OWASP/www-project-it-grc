from lxml import etree
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user


@tagged("post_install", "-at_install")
class TestSpanishTranslation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("es_ES")
        cls.env["ir.module.module"]._load_module_terms(["grcbit_ai"], ["es_ES"], overwrite=True)
        cls.user = new_test_user(
            cls.env, login="ai_spanish_user", groups="base.group_user,grcbit_ai.group_ai_contributor",
            lang="es_ES",
        )

    def test_spanish_user_sees_translated_ui_and_rules(self):
        context = {"lang": self.user.lang}
        action = self.env.ref("grcbit_ai.mcp_server_action").with_context(**context)
        self.assertEqual(action.name, "Servidores MCP")
        system = self.env["ai.system"].with_user(self.user).with_context(**context)
        system_fields = system.fields_get(["use_case_ids"])
        self.assertEqual(system_fields["use_case_ids"]["string"], "Casos Uso IA")
        use_case_fields = self.env["ai.use.case"].with_user(self.user).with_context(**context).fields_get(
            ["risk_id", "data_inventory_ids"],
        )
        self.assertEqual(use_case_fields["risk_id"]["string"], "Riesgo")
        self.assertEqual(use_case_fields["data_inventory_ids"]["string"], "Inventario Datos")
        llm = self.env["llm.model"].with_user(self.user).with_context(**context)
        provider_field = llm.fields_get(["provider", "hosting_type"])
        self.assertEqual(provider_field["provider"]["string"], "Proveedor")
        self.assertEqual(dict(provider_field["hosting_type"]["selection"])["cloud_hosted"], "Alojado en la nube")
        self.assertIn("El proveedor opera el modelo", provider_field["hosting_type"]["help"])
        menu = self.env.ref("grcbit_ai.mcp_menu_group").with_context(**context)
        self.assertEqual(menu.name, "Recursos MCP")
        root = self.env.ref("grcbit_ai.mcp_server_menu_root")
        self.assertEqual(root.with_context(lang="en_US").name, "AI")
        self.assertEqual(root.with_context(**context).name, "IA")
        server_model = self.env["mcp.server"].with_user(self.user).with_context(**context)
        arch = etree.fromstring(server_model.get_view(self.env.ref("grcbit_ai.mcp_server_view_form").id, "form")["arch"])
        self.assertEqual(arch.xpath("//button[@name='action_scan_mcp_server']/@string"), ["Analizar servidor MCP"])
        rule = self.env.ref("grcbit_ai.rule_anonymous_access").with_user(self.user).with_context(**context)
        self.assertEqual(rule.title, "Punto de conexión MCP accesible sin credenciales")

    def test_ai_application_governance_translations(self):
        application = self.env["ai.application"].with_user(self.user).with_context(lang=self.user.lang)
        fields = application.fields_get(["name", "application_type", "status"])
        self.assertEqual(fields["name"]["string"], "Aplicación IA")
        self.assertEqual(
            dict(fields["application_type"]["selection"])["web_application"],
            "Aplicación Web",
        )
        self.assertEqual(
            dict(fields["status"]["selection"])["development"],
            "En Desarrollo",
        )

    def test_integration_translations(self):
        self.env["res.lang"]._activate_lang("es_MX")
        self.env["ir.module.module"]._load_module_terms(["grcbit_ai"], ["es_ES", "es_MX"], overwrite=True)
        self.env.invalidate_all()
        for language in ("es_ES", "es_MX"):
            self.assertEqual(self.env.ref("grcbit_ai.ai_agent_menu_group").with_context(lang=language).name,
                             "Agentes Aplicaciones IA")
            self.assertEqual(self.env.ref("grcbit_ai.ai_integration_menu_group").with_context(lang=language).name,
                             "Integraciones")
            self.assertEqual(self.env.ref("grcbit_ai.ai_data_source_menu").with_context(lang=language).name,
                             "Fuentes Datos IA")
            fields = self.env["ai.integration"].with_context(lang=language).fields_get(["application_id"])
            self.assertEqual(fields["application_id"]["string"], "Aplicación IA")
            server_fields = self.env["mcp.server"].with_context(lang=language).fields_get(
                ["mcp_lethal_trifecta", "risk_level"],
            )
            self.assertEqual(server_fields["mcp_lethal_trifecta"]["string"], "Trifecta Letal MCP")
            self.assertIn("herramientas archivadas", server_fields["mcp_lethal_trifecta"]["help"])
            self.assertIn("último análisis completado", server_fields["risk_level"]["help"])
            tool = self.env["mcp.server.tool"].with_user(self.user).with_context(lang=language)
            tool_arch = etree.fromstring(tool.get_view(
                self.env.ref("grcbit_ai.mcp_server_tool_architecture_view_form").id, "form",
            )["arch"])
            self.assertEqual(tool_arch.xpath("//button[@name='action_create_trifecta_scorecard']/@string"),
                             ["Agregar evaluación"])
            scorecard = self.env["mcp.trifecta.scorecard"].with_context(lang=language)
            scorecard_arch = etree.fromstring(scorecard.get_view(
                self.env.ref("grcbit_ai.mcp_trifecta_scorecard_view_form").id, "form",
            )["arch"])
            self.assertIn("Lee Datos Privados", scorecard_arch.xpath("//group/@string"))
            model = self.env["ai.integration"].with_context(lang=language)
            arch = etree.fromstring(model.get_view(self.env.ref("grcbit_ai.ai_integration_view_form").id, "form")["arch"])
            self.assertEqual(arch.xpath("//page[@name='it_systems']/@string"), ["Sistemas de TI"])
            self.assertEqual(arch.xpath("//page[@name='data_sources']/@string"), ["Fuentes Datos IA"])

    def test_scanner_error_uses_spanish(self):
        server = self.env["mcp.server"].create({"name": "Translation test", "transport": "stdio"})
        with self.assertRaisesRegex(UserError, "El analizador solo admite actualmente el transporte HTTP"):
            server.with_user(self.user).with_context(lang=self.user.lang).action_scan_mcp_server()

    def test_scanner_details_and_notification_use_spanish(self):
        server = self.env["mcp.server"].create({
            "name": "Translation test", "transport": "http", "endpoint_url": "file:///test",
        }).with_user(self.user).with_context(lang=self.user.lang)
        with self.assertRaisesRegex(UserError, "Solo se admiten puntos de conexión MCP HTTP y HTTPS"):
            server.action_scan_mcp_server()

        with patch("odoo.addons.grcbit_ai.models.mcp_server.McpScanner") as scanner:
            scanner.return_value.scan.return_value = {
                "reachable": True, "tools": [{"name": "tool"}], "resources": [],
                "prompts": [], "findings": [],
            }
            notification = server.action_scan_mcp_server()
        self.assertEqual(notification["params"]["title"], "Análisis MCP completado")
        self.assertEqual(notification["params"]["message"], "Se han encontrado 1 herramientas, 0 recursos y 0 prompts.")

    def test_mcp_trifecta_scorecard_translations(self):
        context = {"lang": self.user.lang}
        scorecard = self.env["mcp.trifecta.scorecard"].with_user(self.user).with_context(**context)
        labels = {name: field["string"] for name, field in scorecard.fields_get(
            ["read_private_data", "sees_untrusted_content", "can_exfiltrate", "can_exfiltrate_description"],
        ).items()}
        self.assertEqual(labels["read_private_data"], "Lee Datos Privados")
        self.assertEqual(labels["sees_untrusted_content"], "Ve Contenido No Confiable")
        self.assertEqual(labels["can_exfiltrate"], "Puede Exfiltrar")
        self.assertEqual(labels["can_exfiltrate_description"], "Descripción de Exfiltración")
        tool = self.env["mcp.server.tool"].with_user(self.user).with_context(**context)
        arch = etree.fromstring(tool.get_view(
            self.env.ref("grcbit_ai.mcp_server_tool_architecture_view_form").id, "form",
        )["arch"])
        self.assertEqual(arch.xpath("//page[@name='trifecta_scorecard']/@string"), ["Evaluación Trifecta"])

    def test_mcp_trifecta_scorecard_help_translations(self):
        self.env["res.lang"]._activate_lang("es_MX")
        self.env["ir.module.module"]._load_module_terms(["grcbit_ai"], ["es_ES", "es_MX"], overwrite=True)
        self.env.invalidate_all()
        for language in ("es_ES", "es_MX"):
            fields = self.env["mcp.trifecta.scorecard"].with_user(self.user).with_context(
                lang=language,
            ).fields_get(["read_private_data", "sees_untrusted_content", "can_exfiltrate"])
            self.assertEqual(
                fields["read_private_data"]["help"],
                "El agente puede leer información sensible, como correos electrónicos, archivos, "
                "mensajes o bases de datos.",
            )
            self.assertEqual(
                fields["sees_untrusted_content"]["help"],
                "El agente procesa texto o datos externos escritos por desconocidos, como correos "
                "electrónicos entrantes, páginas web, documentos compartidos o incidencias públicas de GitHub.",
            )
            self.assertEqual(
                fields["can_exfiltrate"]["help"],
                "El agente puede enviar información fuera de su sistema, por ejemplo, enviando correos "
                "electrónicos, realizando solicitudes web o publicando incidencias públicas.",
            )
