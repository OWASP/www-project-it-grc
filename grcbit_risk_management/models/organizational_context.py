from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class OrganizationalProfile(models.Model):
    _name = "organizational.profile"
    _description = "Organizational Profile and Context"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"
    _order = "name"

    name = fields.Char(string="Name", tracking=True)
    description = fields.Text(string="General Description")
    state = fields.Selection([
        ("draft", "Draft"),
        ("review", "In Review"),
        ("approved", "Approved"),
        ("obsolete", "Obsolete"),
    ], default="draft", required=True, tracking=True, index=True)
    review_date = fields.Date(string="Review Date", tracking=True)
    next_review_date = fields.Date(string="Next Review Date", tracking=True)
    approved_by_id = fields.Many2one("hr.employee", string="Approved By", readonly=True, tracking=True)
    legacy_approver_login = fields.Char(string="Previous Approver Login", readonly=True, copy=False)
    approved_date = fields.Date(string="Approval Date", readonly=True, tracking=True)
    active = fields.Boolean(default=True, tracking=True)

    purpose = fields.Text(string="Purpose and Strategic Direction")
    scope_description = fields.Text(string="Organizational / ISMS Scope")
    business_market = fields.Text(string="Market, Customers and Competition")
    business_compliance = fields.Text(string="Legal, Regulatory and Contractual Environment")
    business_geopolitical = fields.Text(string="Political, Economic and Social Environment")
    business_corporate = fields.Text(string="Governance, Structure, Culture and Capabilities")
    technology_context = fields.Text(string="Technology, Innovation and Cyber Threats")
    environmental_context = fields.Text(string="Environment and Climate Change")

    issue_ids = fields.One2many("organizational.issue", "profile_id", string="Internal and External Factors")
    stakeholder_ids = fields.One2many("organizational.stakeholder", "profile_id", string="Interested Parties")
    requirement_ids = fields.One2many("organizational.requirement", "profile_id", string="Applicable Requirements")
    objective_ids = fields.One2many("company.objective", "profile_id", string="Objectives")
    product_service_ids = fields.One2many("company.product.service", "profile_id", string="Products and Services")
    risk_ids = fields.One2many("company.risk", "profile_id", string="Risks")

    issue_count = fields.Integer(compute="_compute_counts")
    stakeholder_count = fields.Integer(compute="_compute_counts")
    risk_count = fields.Integer(compute="_compute_counts")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("state") == "approved":
                vals["approved_date"] = fields.Date.context_today(self)
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("state") == "approved":
            transitioning = self.filtered(lambda profile: profile.state != "approved")
            already_approved = self - transitioning
            if transitioning:
                super(OrganizationalProfile, transitioning).write({
                    **vals, "approved_date": fields.Date.context_today(self),
                })
            if already_approved:
                super(OrganizationalProfile, already_approved).write(vals)
            return True
        return super().write(vals)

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
            raise UserError(self.env._("Your user must have an employee linked to the current company to approve."))
        self.write({
            "state": "approved",
            "approved_by_id": employee.id,
        })

    def action_reset_draft(self):
        self.write({"state": "draft", "active": True, "approved_by_id": False, "approved_date": False})

    def action_obsolete(self):
        self.write({"state": "obsolete", "active": False})

    @api.constrains("review_date", "next_review_date")
    def _check_review_dates(self):
        for rec in self:
            if rec.review_date and rec.next_review_date and rec.next_review_date < rec.review_date:
                raise ValidationError(self.env._("The next review date cannot be earlier than the review date."))


class OrganizationalIssueCategory(models.Model):
    _name = "organizational.issue.category"
    _description = "Organizational Factor Category"
    _order = "name"

    name = fields.Char(string="Name", required=True, translate=True)
    active = fields.Boolean(default=True)


class OrganizationalIssue(models.Model):
    _name = "organizational.issue"
    _description = "Organizational Factor"
    _order = "sequence, id"

    sequence = fields.Integer(default=10)
    profile_id = fields.Many2one("organizational.profile", required=True, ondelete="cascade", index=True)
    name = fields.Char(string="Factor", required=True)
    issue_type = fields.Selection([("internal", "Internal"), ("external", "External")], string="Factor Type", required=True)
    category = fields.Many2one(
        "organizational.issue.category", string="Category", required=True, ondelete="restrict",
        default=lambda self: self.env.ref("grcbit_risk_management.issue_category_other", raise_if_not_found=False),
    )
    description = fields.Text(string="Description")
    relevance = fields.Selection([("low", "Low"), ("medium", "Medium"), ("high", "High")], default="medium")
    active = fields.Boolean(default=True)


class OrganizationalStakeholder(models.Model):
    _name = "organizational.stakeholder"
    _description = "Interested Party"
    _order = "name"

    profile_id = fields.Many2one("organizational.profile", required=True, ondelete="cascade", index=True)
    name = fields.Char(string="Interested Party", required=True)
    stakeholder_type = fields.Selection([
        ("customer", "Customer"), ("employee", "Personnel"), ("regulator", "Authority"),
        ("supplier", "Supplier / Third Party"), ("shareholder", "Shareholder / Management"),
        ("community", "Community"), ("other", "Other")
    ], default="other", required=True)
    needs_expectations = fields.Text(string="Needs and Expectations")
    influence = fields.Selection([("low", "Low"), ("medium", "Medium"), ("high", "High")], default="medium")
    active = fields.Boolean(default=True)

    def write(self, vals):
        if "profile_id" in vals:
            requirements = self.env["organizational.requirement"].with_context(active_test=False).search([
                ("stakeholder_id", "in", self.ids),
                ("profile_id", "!=", vals["profile_id"]),
            ], limit=1)
            if requirements:
                raise ValidationError(self.env._("The interested party must belong to the same profile as its requirements."))
        return super().write(vals)


class OrganizationalRequirement(models.Model):
    _name = "organizational.requirement"
    _description = "Applicable Requirement"
    _order = "name"

    profile_id = fields.Many2one("organizational.profile", required=True, ondelete="cascade", index=True)
    name = fields.Char(string="Requirement", required=True)
    requirement_type = fields.Selection([
        ("legal", "Legal"), ("regulatory", "Regulatory"), ("contractual", "Contractual"),
        ("standard", "Standard / Framework"), ("internal", "Internal"), ("other", "Other")
    ], required=True, default="other")
    stakeholder_id = fields.Many2one("organizational.stakeholder", string="Interested Party")
    description = fields.Text(string="Description")
    status = fields.Selection([("applicable", "Applicable"), ("review", "In Review"), ("not_applicable", "Not Applicable")], default="review")
    active = fields.Boolean(default=True)

    @api.constrains("profile_id", "stakeholder_id")
    def _check_stakeholder_profile(self):
        for record in self:
            if record.stakeholder_id and record.stakeholder_id.profile_id != record.profile_id:
                raise ValidationError(self.env._("The interested party must belong to the same profile."))


class CompanyObjective(models.Model):
    _name = "company.objective"
    _description = "Company Objective"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "objective_name"
    _order = "objective_name"

    objective_name = fields.Char(string="Name", tracking=True)
    objective_description = fields.Text(string="Description", tracking=True)
    profile_id = fields.Many2one("organizational.profile", string="Organizational Profile", ondelete="set null", index=True)
    owner_id = fields.Many2one("hr.employee", string="Responsible", tracking=True)
    legacy_owner_login = fields.Char(string="Previous Responsible Login", readonly=True, copy=False)
    target = fields.Char(string="Target / Achievement Criteria")
    target_date = fields.Date(string="Target Date")
    indicator = fields.Char(string="Indicator")
    status = fields.Selection([("draft", "Draft"), ("active", "Active"), ("achieved", "Achieved"), ("cancelled", "Cancelled")], default="draft", tracking=True)
    active = fields.Boolean(default=True)


class CompanyProductService(models.Model):
    _name = "company.product.service"
    _description = "Company Product or Service"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"
    _order = "name"

    name = fields.Char(string="Name", required=True, tracking=True)
    description = fields.Text(string="Description", tracking=True)
    type_product_service = fields.Selection([("product", "Product"), ("service", "Service")], string="Type", required=True, tracking=True)
    profile_id = fields.Many2one("organizational.profile", string="Organizational Profile", ondelete="set null", index=True)
    criticality = fields.Selection([("low", "Low"), ("medium", "Medium"), ("high", "High"), ("critical", "Critical")], default="medium")
    dependencies = fields.Text(string="Dependencies and Interfaces")
    active = fields.Boolean(default=True)


class CompanyRisk(models.Model):
    _name = "company.risk"
    _description = "Strategic Risk"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "risk_name"
    _order = "risk_name"

    risk_name = fields.Char(string="Name", tracking=True)
    risk_description = fields.Text(string="Description")
    risk_consequence = fields.Text(string="Consequence")
    company_objective_id = fields.Many2many("company.objective", string="Affected Objectives")
    risk_classification = fields.Many2many("risk.classification", string="Risk Category")
    profile_id = fields.Many2one("organizational.profile", string="Organizational Profile", ondelete="set null", index=True, tracking=True)
    owner_id = fields.Many2one("hr.employee", string="Risk Owner", tracking=True)
    legacy_owner_login = fields.Char(string="Previous Responsible Login", readonly=True, copy=False)
    source = fields.Char(string="Source / Cause")
    existing_controls = fields.Text(string="Existing Controls and Evidence")
    likelihood = fields.Many2one("probability.level", string="Probability", tracking=True, ondelete="restrict")
    impact = fields.Many2one("impact.level", string="Impact", tracking=True, ondelete="restrict")
    likelihood_value = fields.Integer(related="likelihood.value")
    impact_value = fields.Integer(related="impact.value")
    treatment_option = fields.Selection([("avoid", "Avoid"), ("mitigate", "Mitigate"), ("transfer", "Share / Transfer"), ("accept", "Accept")], tracking=True)
    treatment_plan = fields.Text(string="Treatment Plan")
    risk_level = fields.Many2one("risk.level", string="Risk Level", compute="_compute_risk_level")
    risk_level_value = fields.Integer(related="risk_level.value")
    acceptance_justification = fields.Text(string="Acceptance Justification")
    review_date = fields.Date(string="Review Date")
    active = fields.Boolean(default=True)

    @api.constrains("treatment_option", "acceptance_justification")
    def _check_acceptance_justification(self):
        for risk in self:
            if risk.treatment_option == "accept" and not (risk.acceptance_justification or "").strip():
                raise ValidationError(self.env._("Acceptance justification is required when accepting the risk."))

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
