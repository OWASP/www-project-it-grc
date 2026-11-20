from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class OrganizationalProfile(models.Model):
    _name = "organizational.profile"
    _description = "Perfil y contexto organizacional"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"
    _order = "name"

    name = fields.Char(string="Nombre", tracking=True)
    description = fields.Text(string="Descripción general")
    state = fields.Selection([
        ("draft", "Borrador"),
        ("review", "En revisión"),
        ("approved", "Aprobado"),
        ("obsolete", "Obsoleto"),
    ], default="draft", required=True, tracking=True, index=True)
    review_date = fields.Date(string="Fecha de revisión", tracking=True)
    next_review_date = fields.Date(string="Próxima revisión", tracking=True)
    approved_by_id = fields.Many2one("hr.employee", string="Aprobado por", readonly=True, tracking=True)
    legacy_approver_login = fields.Char(string="Usuario aprobador anterior", readonly=True, copy=False)
    approved_date = fields.Date(string="Fecha de aprobación", readonly=True, tracking=True)
    active = fields.Boolean(default=True, tracking=True)

    purpose = fields.Text(string="Propósito y dirección estratégica")
    scope_description = fields.Text(string="Alcance organizacional / SGSI")
    business_market = fields.Text(string="Mercado, clientes y competencia")
    business_compliance = fields.Text(string="Entorno legal, regulatorio y contractual")
    business_geopolitical = fields.Text(string="Entorno político, económico y social")
    business_corporate = fields.Text(string="Gobierno, estructura, cultura y capacidades")
    technology_context = fields.Text(string="Tecnología, innovación y ciberamenazas")
    environmental_context = fields.Text(string="Ambiente y cambio climático")

    issue_ids = fields.One2many("organizational.issue", "profile_id", string="Cuestiones internas y externas")
    stakeholder_ids = fields.One2many("organizational.stakeholder", "profile_id", string="Partes interesadas")
    requirement_ids = fields.One2many("organizational.requirement", "profile_id", string="Requisitos aplicables")
    objective_ids = fields.One2many("company.objective", "profile_id", string="Objetivos")
    product_service_ids = fields.One2many("company.product.service", "profile_id", string="Productos y servicios")
    risk_ids = fields.One2many("company.risk", "profile_id", string="Riesgos")

    it_asset_ids = fields.Many2many(
        "it.inventory", "org_profile_it_inventory_rel", "profile_id", "asset_id",
        string="Activos de TI"
    )
    process_ids = fields.Many2many(
        "business.process", "org_profile_business_process_rel", "profile_id", "process_id",
        string="Procesos"
    )
    third_party_ids = fields.Many2many(
        "third.party", "org_profile_third_party_rel", "profile_id", "third_party_id",
        string="Terceros / vendors"
    )
    data_inventory_ids = fields.Many2many(
        "data.inventory", "org_profile_data_inventory_rel", "profile_id", "data_id",
        string="Datos e información"
    )
    physical_location_ids = fields.Many2many(
        "physical.location", "org_profile_physical_location_rel", "profile_id", "location_id",
        string="Physical Locations",
    )

    issue_count = fields.Integer(compute="_compute_counts")
    stakeholder_count = fields.Integer(compute="_compute_counts")
    risk_count = fields.Integer(compute="_compute_counts")

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        arch, view = super()._get_view(view_id=view_id, view_type=view_type, **options)
        if view_type in ("form", "list"):
            if not arch.xpath(".//field[@name='state' and not(ancestor::field)]"):
                from lxml import etree
                arch.insert(0, etree.Element("field", name="state", **{
                    "invisible" if view_type == "form" else "column_invisible": "1",
                }))
            for field in arch.xpath(".//field[not(ancestor::field)]"):
                readonly = field.get("readonly")
                condition = "state in ('approved', 'obsolete')"
                field.set("readonly", f"({readonly}) or {condition}" if readonly else condition)
        return arch, view

    @api.depends("issue_ids", "stakeholder_ids", "risk_ids")
    def _compute_counts(self):
        for rec in self:
            rec.issue_count = len(rec.issue_ids)
            rec.stakeholder_count = len(rec.stakeholder_ids)
            rec.risk_count = len(rec.risk_ids)

    def action_submit_review(self):
        self.write({"state": "review", "approved_by_id": False, "approved_date": False})

    def action_approve(self):
        employee = self.env.user.employee_id
        if not employee:
            raise UserError(self.env._("Su usuario debe tener un empleado vinculado en la compañía actual para aprobar."))
        self.write({
            "state": "approved",
            "approved_by_id": employee.id,
            "approved_date": fields.Date.context_today(self),
        })

    def action_reset_draft(self):
        self.write({"state": "draft", "active": True, "approved_by_id": False, "approved_date": False})

    def action_obsolete(self):
        self.write({"state": "obsolete", "active": False})

    @api.constrains("review_date", "next_review_date")
    def _check_review_dates(self):
        for rec in self:
            if rec.review_date and rec.next_review_date and rec.next_review_date < rec.review_date:
                raise ValidationError(self.env._("La próxima revisión no puede ser anterior a la fecha de revisión."))


class OrganizationalIssueCategory(models.Model):
    _name = "organizational.issue.category"
    _description = "Categoría de cuestión organizacional"
    _order = "name"

    name = fields.Char(string="Nombre", required=True, translate=True)
    active = fields.Boolean(default=True)


class OrganizationalIssue(models.Model):
    _name = "organizational.issue"
    _description = "Cuestión organizacional"
    _order = "sequence, id"

    sequence = fields.Integer(default=10)
    profile_id = fields.Many2one("organizational.profile", required=True, ondelete="cascade", index=True)
    name = fields.Char(string="Factor", required=True)
    issue_type = fields.Selection([("internal", "Interna"), ("external", "Externa")], required=True)
    category = fields.Many2one(
        "organizational.issue.category", string="Categoría", required=True, ondelete="restrict",
        default=lambda self: self.env.ref("grcbit_risk_management.issue_category_other", raise_if_not_found=False),
    )
    description = fields.Text(string="Descripción")
    relevance = fields.Selection([("low", "Baja"), ("medium", "Media"), ("high", "Alta")], default="medium")
    impact = fields.Text(string="Impacto en el SGSI / negocio")
    active = fields.Boolean(default=True)


class OrganizationalStakeholder(models.Model):
    _name = "organizational.stakeholder"
    _description = "Parte interesada"
    _order = "name"

    profile_id = fields.Many2one("organizational.profile", required=True, ondelete="cascade", index=True)
    name = fields.Char(string="Parte interesada", required=True)
    stakeholder_type = fields.Selection([
        ("customer", "Cliente"), ("employee", "Personal"), ("regulator", "Autoridad"),
        ("supplier", "Proveedor / tercero"), ("shareholder", "Accionista / dirección"),
        ("community", "Comunidad"), ("other", "Otra")
    ], default="other", required=True)
    needs_expectations = fields.Text(string="Necesidades y expectativas")
    influence = fields.Selection([("low", "Baja"), ("medium", "Media"), ("high", "Alta")], default="medium")
    communication = fields.Text(string="Comunicación / seguimiento")
    active = fields.Boolean(default=True)

    def write(self, vals):
        if "profile_id" in vals:
            requirements = self.env["organizational.requirement"].with_context(active_test=False).search([
                ("stakeholder_id", "in", self.ids),
                ("profile_id", "!=", vals["profile_id"]),
            ], limit=1)
            if requirements:
                raise ValidationError(self.env._("La parte interesada debe pertenecer al mismo perfil que sus requisitos."))
        return super().write(vals)


class OrganizationalRequirement(models.Model):
    _name = "organizational.requirement"
    _description = "Requisito aplicable"
    _order = "name"

    profile_id = fields.Many2one("organizational.profile", required=True, ondelete="cascade", index=True)
    name = fields.Char(string="Requisito", required=True)
    requirement_type = fields.Selection([
        ("legal", "Legal"), ("regulatory", "Regulatorio"), ("contractual", "Contractual"),
        ("standard", "Norma / marco"), ("internal", "Interno"), ("other", "Otro")
    ], required=True, default="other")
    stakeholder_id = fields.Many2one("organizational.stakeholder", string="Parte interesada")
    description = fields.Text(string="Descripción")
    status = fields.Selection([("applicable", "Aplicable"), ("review", "En revisión"), ("not_applicable", "No aplicable")], default="review")
    justification = fields.Text(string="Justificación")
    active = fields.Boolean(default=True)

    @api.constrains("profile_id", "stakeholder_id")
    def _check_stakeholder_profile(self):
        for record in self:
            if record.stakeholder_id and record.stakeholder_id.profile_id != record.profile_id:
                raise ValidationError(self.env._("La parte interesada debe pertenecer al mismo perfil."))


class CompanyObjective(models.Model):
    _name = "company.objective"
    _description = "Objetivo de la compañía"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "objective_name"
    _order = "objective_name"

    objective_name = fields.Char(string="Nombre", tracking=True)
    objective_description = fields.Text(string="Descripción", tracking=True)
    profile_id = fields.Many2one("organizational.profile", string="Perfil organizacional", ondelete="set null", index=True)
    owner_id = fields.Many2one("hr.employee", string="Responsable", tracking=True)
    legacy_owner_login = fields.Char(string="Usuario responsable anterior", readonly=True, copy=False)
    target = fields.Char(string="Meta / criterio de logro")
    target_date = fields.Date(string="Fecha objetivo")
    indicator = fields.Char(string="Indicador")
    status = fields.Selection([("draft", "Borrador"), ("active", "Activo"), ("achieved", "Logrado"), ("cancelled", "Cancelado")], default="draft", tracking=True)
    active = fields.Boolean(default=True)


class CompanyProductService(models.Model):
    _name = "company.product.service"
    _description = "Producto o servicio de la compañía"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"
    _order = "name"

    name = fields.Char(string="Nombre", required=True, tracking=True)
    description = fields.Text(string="Descripción", tracking=True)
    type_product_service = fields.Selection([("product", "Producto"), ("service", "Servicio")], string="Tipo", required=True, tracking=True)
    profile_id = fields.Many2one("organizational.profile", string="Perfil organizacional", ondelete="set null", index=True)
    criticality = fields.Selection([("low", "Baja"), ("medium", "Media"), ("high", "Alta"), ("critical", "Crítica")], default="medium")
    dependencies = fields.Text(string="Dependencias e interfaces")
    active = fields.Boolean(default=True)


class CompanyRisk(models.Model):
    _name = "company.risk"
    _description = "Riesgo estratégico"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "risk_name"
    _order = "risk_name"

    risk_name = fields.Char(string="Nombre", tracking=True)
    risk_description = fields.Text(string="Descripción")
    risk_consequence = fields.Text(string="Consecuencia")
    company_objective_id = fields.Many2many("company.objective", string="Objetivos afectados")
    risk_classification = fields.Many2many("risk.classification", string="Categoría de riesgo")
    profile_id = fields.Many2one("organizational.profile", string="Perfil organizacional", ondelete="set null", index=True, tracking=True)
    owner_id = fields.Many2one("hr.employee", string="Propietario del riesgo", tracking=True)
    legacy_owner_login = fields.Char(string="Usuario responsable anterior", readonly=True, copy=False)
    source = fields.Char(string="Fuente / causa")
    existing_controls = fields.Text(string="Controles existentes y evidencia")
    likelihood = fields.Many2one("probability.level", string="Probabilidad", tracking=True, ondelete="restrict")
    impact = fields.Many2one("impact.level", string="Impacto", tracking=True, ondelete="restrict")
    likelihood_value = fields.Integer(related="likelihood.value")
    impact_value = fields.Integer(related="impact.value")
    treatment_option = fields.Selection([("avoid", "Evitar"), ("mitigate", "Mitigar"), ("transfer", "Compartir / transferir"), ("accept", "Aceptar")], tracking=True)
    treatment_plan = fields.Text(string="Plan de tratamiento")
    risk_level = fields.Many2one("risk.level", string="Nivel de riesgo", compute="_compute_risk_level")
    risk_level_value = fields.Integer(related="risk_level.value")
    acceptance_justification = fields.Text(string="Justificación de aceptación")
    review_date = fields.Date(string="Fecha de revisión")
    active = fields.Boolean(default=True)

    @api.constrains("treatment_option", "acceptance_justification")
    def _check_acceptance_justification(self):
        for risk in self:
            if risk.treatment_option == "accept" and not (risk.acceptance_justification or "").strip():
                raise ValidationError(self.env._("La justificación de aceptación es obligatoria al aceptar el riesgo."))

    @api.depends("likelihood", "impact")
    def _compute_risk_level(self):
        combinations = self.env["inherent.risk.level"].search([
            ("probability_level_id", "in", self.mapped("likelihood").ids),
            ("impact_level_id", "in", self.mapped("impact").ids),
        ], order="id")
        levels = {}
        for combination in combinations:
            key = (combination.probability_level_id.id, combination.impact_level_id.id)
            levels.setdefault(key, combination.risk_level_id)
        for risk in self:
            risk.risk_level = levels.get((risk.likelihood.id, risk.impact.id), False)
