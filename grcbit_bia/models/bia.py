from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


TIME_SELECTION = [("minutes", "Minutes"), ("hours", "Hours"), ("days", "Days"), ("weeks", "Weeks")]
TIME_FACTORS = {"minutes": 1 / 60, "hours": 1, "days": 24, "weeks": 168}
BIA_STATE_SELECTION = [
    ("draft", "Draft"), ("in_assessment", "In Assessment"), ("pending_review", "Pending Review"),
    ("approved", "Approved"), ("superseded", "Superseded"), ("expired", "Expired"),
    ("cancelled", "Cancelled"),
]


def to_hours(value, unit):
    return (value or 0) * TIME_FACTORS[unit or "hours"]


class GrcBiaImpactCategory(models.Model):
    _name = "grc.bia.impact.category"
    _description = "BIA Impact Category"
    _order = "sequence, name"
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    description = fields.Text(translate=True)
    guidance = fields.Html(translate=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one("res.company", index=True)
    requires_financial_value = fields.Boolean()
    active = fields.Boolean(default=True)

    _code_company = models.UniqueIndex("(code, COALESCE(company_id, 0))", "The impact category code must be unique per company.")


class GrcBiaImpactLevel(models.Model):
    _name = "grc.bia.impact.level"
    _description = "BIA Impact Level"
    _order = "score, sequence, name"
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    score = fields.Integer(required=True, default=1)
    color = fields.Integer()
    description = fields.Text(translate=True)
    is_unacceptable = fields.Boolean()
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one("res.company", index=True)
    active = fields.Boolean(default=True)

    _code_company = models.UniqueIndex("(code, COALESCE(company_id, 0))", "The impact level code must be unique per company.")
    _score_positive = models.Constraint("CHECK (score >= 0)", "The impact score cannot be negative.")


class GrcBiaAnalysis(models.Model):
    _name = "grc.bia.analysis"
    _description = "Business Impact Analysis"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "analysis_date desc, version desc, id desc"
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(required=True, default=lambda self: self.env._("New"), copy=False, readonly=True, index=True)
    process_id = fields.Many2one("business.process", required=True, ondelete="restrict", index=True, tracking=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company, index=True)
    version = fields.Integer(required=True, default=1, copy=False, tracking=True)
    previous_version_id = fields.Many2one("grc.bia.analysis", copy=False, readonly=True, check_company=True, ondelete="restrict")
    next_version_ids = fields.One2many("grc.bia.analysis", "previous_version_id")
    is_current = fields.Boolean(default=False, copy=False, index=True, tracking=True)
    active = fields.Boolean(default=True)
    state = fields.Selection(BIA_STATE_SELECTION, required=True, default="draft", copy=False, tracking=True, index=True)
    scope = fields.Html(required=True, translate=True)
    assumptions = fields.Html(translate=True)
    exclusions = fields.Html(translate=True)
    methodology = fields.Html(translate=True)
    operating_schedule = fields.Text(translate=True)
    normal_capacity = fields.Float()
    capacity_uom = fields.Char(translate=True)
    maximum_backlog = fields.Float()
    backlog_uom = fields.Char(translate=True)
    owner_id = fields.Many2one("hr.employee", tracking=True, check_company=True)
    analyst_id = fields.Many2one("hr.employee", required=True, tracking=True, check_company=True)
    participant_ids = fields.Many2many("hr.employee", "grc_bia_analysis_participant_rel", "analysis_id", "employee_id", check_company=True)
    approver_id = fields.Many2one("hr.employee", required=True, tracking=True, check_company=True)
    analysis_date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    submitted_date = fields.Date(copy=False, readonly=True)
    approval_date = fields.Date(copy=False, readonly=True, tracking=True)
    next_review_date = fields.Date(copy=False, tracking=True)
    review_interval_months = fields.Integer(default=12)
    rejection_reason = fields.Text(copy=False, tracking=True)
    minimum_capacity = fields.Float(string="MBCO Capacity")
    mbco_percentage = fields.Float(string="MBCO (%)", compute="_compute_mbco_percentage", store=True)
    minimum_service_description = fields.Text(string="MBCO Description", translate=True)
    rto_value = fields.Float(string="RTO", tracking=True)
    rto_unit = fields.Selection(TIME_SELECTION, default="hours", required=True, tracking=True)
    rto_hours = fields.Float(compute="_compute_objective_hours", store=True)
    mtpd_value = fields.Float(string="MTPD / MAO", tracking=True)
    mtpd_unit = fields.Selection(TIME_SELECTION, default="hours", required=True, tracking=True)
    mtpd_hours = fields.Float(compute="_compute_objective_hours", store=True)
    normal_recovery_value = fields.Float()
    normal_recovery_unit = fields.Selection(TIME_SELECTION, default="hours", required=True)
    normal_recovery_hours = fields.Float(compute="_compute_objective_hours", store=True)
    objectives_justification = fields.Html(translate=True)
    suggested_rto_hours = fields.Float(compute="_compute_impact_summary", store=True)
    suggested_mtpd_hours = fields.Float(compute="_compute_impact_summary", store=True)
    first_unacceptable_assessment_id = fields.Many2one("grc.bia.impact.assessment", compute="_compute_impact_summary", store=True)
    maximum_impact_level_id = fields.Many2one("grc.bia.impact.level", compute="_compute_impact_summary", store=True)
    maximum_impact_score = fields.Integer(compute="_compute_impact_summary", store=True)
    completeness_percentage = fields.Float(compute="_compute_completeness", store=True)
    scenario_ids = fields.One2many("grc.bia.scenario", "analysis_id", copy=False)
    horizon_ids = fields.One2many("grc.bia.time.horizon", "analysis_id", copy=False)
    assessment_ids = fields.One2many("grc.bia.impact.assessment", "analysis_id", copy=False)
    critical_period_ids = fields.One2many("grc.bia.critical.period", "analysis_id", copy=False)
    workaround_ids = fields.One2many("grc.bia.workaround", "analysis_id", copy=False)
    resource_ids = fields.One2many("grc.bia.minimum.resource", "analysis_id", copy=False)
    dependency_ids = fields.One2many("grc.bia.process.dependency", "analysis_id", copy=False)
    action_ids = fields.One2many("grc.bia.action", "analysis_id", copy=False)
    it_relation_ids = fields.One2many("grc.bia.it.relation", "analysis_id", copy=False)
    data_relation_ids = fields.One2many("grc.bia.data.relation", "analysis_id", copy=False)
    third_party_relation_ids = fields.One2many("grc.bia.third.party.relation", "analysis_id", copy=False)
    history_ids = fields.One2many("grc.bia.state.history", "analysis_id", copy=False, readonly=True)

    _version_unique = models.Constraint("UNIQUE(process_id, version, company_id)", "A BIA version already exists for this process and company.")
    _code_unique = models.Constraint("UNIQUE(code)", "The BIA code must be unique.")
    _version_positive = models.Constraint("CHECK(version > 0)", "The BIA version must be positive.")
    _current_unique = models.UniqueIndex("(process_id, company_id) WHERE is_current", "Only one current BIA is allowed per process and company.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("state", "draft") != "draft" or vals.get("is_current"):
                raise ValidationError(self.env._("A new BIA must be a draft."))
            vals["code"] = self.env["ir.sequence"].next_by_code("grc.bia.analysis")
            if not vals["code"]:
                raise UserError(self.env._("The BIA sequence is not configured."))
            if vals.get("process_id"):
                process = self.env["business.process"].browse(vals["process_id"])
                vals.setdefault("name", self.env._("BIA - %s", process.display_name))
                vals.setdefault("owner_id", process.process_owner.id)
        records = super().create(vals_list)
        records._log_state(False, "draft")
        return records

    def _log_state(self, old, new):
        self.env["grc.bia.state.history"].sudo().create([
            {"analysis_id": record.id, "from_state": old, "to_state": new, "changed_by_id": self.env.user.id}
            for record in self
        ])

    def write(self, vals):
        self._require_group("grcbit_bia.group_bia_analyst", "grcbit_bia.group_bia_manager")
        if {"state", "is_current", "approval_date", "submitted_date", "version", "previous_version_id", "code"} & vals.keys():
            raise AccessError(self.env._("Use the BIA workflow actions to change status or version."))
        if any(record.state not in ("draft", "in_assessment") for record in self):
            raise UserError(self.env._("Only draft or in-assessment BIAs may be edited."))
        return super().write(vals)

    def unlink(self):
        if any(record.state not in ("draft", "cancelled") for record in self):
            raise UserError(self.env._("Only draft or cancelled BIAs may be deleted."))
        return super().unlink()

    def _transition(self, state, **values):
        for record in self:
            old = record.state
            super(GrcBiaAnalysis, record).write({"state": state, **values})
            record._log_state(old, state)

    @api.onchange("process_id")
    def _onchange_process_id(self):
        if self.process_id:
            self.owner_id = self.process_id.process_owner
            if not self.name:
                self.name = self.env._("BIA - %s", self.process_id.display_name)

    @api.depends("minimum_capacity", "normal_capacity")
    def _compute_mbco_percentage(self):
        for record in self:
            record.mbco_percentage = 100 * record.minimum_capacity / record.normal_capacity if record.normal_capacity else 0

    @api.depends("rto_value", "rto_unit", "mtpd_value", "mtpd_unit", "normal_recovery_value", "normal_recovery_unit")
    def _compute_objective_hours(self):
        for record in self:
            record.rto_hours = to_hours(record.rto_value, record.rto_unit)
            record.mtpd_hours = to_hours(record.mtpd_value, record.mtpd_unit)
            record.normal_recovery_hours = to_hours(record.normal_recovery_value, record.normal_recovery_unit)

    @api.depends("assessment_ids.impact_level_id", "assessment_ids.impact_level_id.score",
                 "assessment_ids.impact_level_id.is_unacceptable", "assessment_ids.horizon_id.hours", "horizon_ids.hours")
    def _compute_impact_summary(self):
        for record in self:
            assessments = record.assessment_ids.filtered("impact_level_id")
            maximum = assessments.sorted(key=lambda item: (item.impact_level_id.score, -item.horizon_id.hours), reverse=True)[:1]
            first = assessments.filtered(lambda item: item.impact_level_id.is_unacceptable and item.horizon_id).sorted(
                key=lambda item: (item.horizon_id.hours, -item.impact_level_id.score))[:1]
            record.maximum_impact_level_id = maximum.impact_level_id if maximum else False
            record.maximum_impact_score = maximum.impact_level_id.score if maximum else 0
            record.first_unacceptable_assessment_id = first
            record.suggested_mtpd_hours = first.horizon_id.hours if first else 0
            previous = record.horizon_ids.filtered(lambda horizon: first and horizon.hours < first.horizon_id.hours).sorted(
                key=lambda horizon: horizon.hours, reverse=True)[:1]
            record.suggested_rto_hours = (previous.hours if previous else first.horizon_id.hours / 2) if first else 0

    @api.depends("scope", "scenario_ids", "horizon_ids", "assessment_ids", "rto_hours", "mtpd_hours",
                 "minimum_capacity", "minimum_service_description", "owner_id", "analyst_id", "approver_id", "objectives_justification")
    def _compute_completeness(self):
        for record in self:
            checks = [record.scope, record.scenario_ids, record.horizon_ids, record.assessment_ids,
                      record.rto_hours > 0, record.mtpd_hours > 0, record.minimum_capacity > 0 and record.minimum_service_description,
                      record.owner_id, record.analyst_id, record.approver_id, record.objectives_justification]
            record.completeness_percentage = 100 * sum(bool(value) for value in checks) / len(checks)

    @api.constrains("rto_value", "rto_unit", "mtpd_value", "mtpd_unit", "normal_recovery_value", "normal_recovery_unit",
                    "normal_capacity", "minimum_capacity", "review_interval_months", "analysis_date", "next_review_date")
    def _check_objectives(self):
        for record in self:
            if min(record.rto_value, record.mtpd_value, record.normal_recovery_value, record.normal_capacity, record.minimum_capacity) < 0:
                raise ValidationError(self.env._("Recovery times and capacities cannot be negative."))
            if record.rto_hours and record.mtpd_hours and record.rto_hours >= record.mtpd_hours:
                raise ValidationError(self.env._("RTO must be lower than MTPD / MAO."))
            if record.normal_recovery_hours and record.rto_hours and record.normal_recovery_hours < record.rto_hours:
                raise ValidationError(self.env._("Normal recovery time cannot be lower than RTO."))
            if record.normal_capacity and record.minimum_capacity > record.normal_capacity:
                raise ValidationError(self.env._("MBCO capacity cannot exceed normal capacity."))
            if record.review_interval_months <= 0:
                raise ValidationError(self.env._("The review interval must be greater than zero."))
            if record.next_review_date and record.analysis_date and record.next_review_date < record.analysis_date:
                raise ValidationError(self.env._("The next review date cannot be before the analysis date."))

    def _check_approval_completeness(self):
        self.ensure_one()
        if self.completeness_percentage < 100:
            raise ValidationError(self.env._("Complete the BIA and continuity objectives before submitting or approving."))
        combinations = {(a.scenario_id.id, a.horizon_id.id) for a in self.assessment_ids}
        missing = [self.env._("%(scenario)s / %(horizon)s", scenario=s.name, horizon=h.label)
                   for s in self.scenario_ids for h in self.horizon_ids if (s.id, h.id) not in combinations]
        if missing:
            raise ValidationError(self.env._("Missing impact assessments: %s", ", ".join(missing)))
        if self.rto_hours >= self.mtpd_hours:
            raise ValidationError(self.env._("RTO must be lower than MTPD / MAO."))

    def _require_group(self, *groups):
        if not self.env.is_superuser() and not any(self.env.user.has_group(group) for group in groups):
            raise AccessError(self.env._("You do not have permission for this BIA transition."))

    def action_start_assessment(self):
        self._require_group("grcbit_bia.group_bia_analyst", "grcbit_bia.group_bia_manager")
        for record in self:
            if record.state != "draft":
                raise UserError(self.env._("Only a draft BIA can start assessment."))
            record._transition("in_assessment")
        return True

    def action_apply_suggestions(self):
        self._require_group("grcbit_bia.group_bia_analyst", "grcbit_bia.group_bia_manager")
        for record in self:
            if record.state not in ("draft", "in_assessment"):
                raise UserError(self.env._("Suggestions can only be applied while preparing the BIA."))
            if record.suggested_rto_hours and record.suggested_mtpd_hours:
                record.write({"rto_value": record.suggested_rto_hours, "rto_unit": "hours",
                              "mtpd_value": record.suggested_mtpd_hours, "mtpd_unit": "hours"})
        return True

    def action_submit_review(self):
        self._require_group("grcbit_bia.group_bia_analyst", "grcbit_bia.group_bia_manager")
        for record in self:
            if record.state not in ("draft", "in_assessment"):
                raise UserError(self.env._("Only a draft or in-assessment BIA can be submitted."))
            record._check_approval_completeness()
            record._transition("pending_review", submitted_date=fields.Date.context_today(record))
            if record.approver_id.user_id:
                record.activity_schedule("grcbit_bia.mail_activity_type_bia_approval",
                                         user_id=record.approver_id.user_id.id,
                                         summary=self.env._("Approve BIA %s", record.code))
        return True

    def action_approve(self):
        self._require_group("grcbit_bia.group_bia_approver", "base.group_system")
        for record in self:
            if record.state != "pending_review":
                raise UserError(self.env._("Only a BIA pending review can be approved."))
            record._check_approval_completeness()
            self.env.cr.execute("SELECT id FROM business_process WHERE id = %s FOR UPDATE", [record.process_id.id])
            current = self.search([("process_id", "=", record.process_id.id), ("company_id", "=", record.company_id.id),
                                   ("is_current", "=", True), ("id", "!=", record.id)])
            for previous in current:
                previous._transition("superseded", is_current=False)
            today = fields.Date.context_today(record)
            record._transition("approved", approval_date=today, next_review_date=today + relativedelta(months=record.review_interval_months),
                               is_current=True, rejection_reason=False)
            activity_type = self.env.ref("grcbit_bia.mail_activity_type_bia_approval")
            record.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type).action_feedback(feedback=self.env._("BIA approved."))
        return True

    def action_reject(self):
        self._require_group("grcbit_bia.group_bia_approver", "base.group_system")
        for record in self:
            if record.state != "pending_review":
                raise UserError(self.env._("Only a BIA pending review can be rejected."))
            record._transition("draft", is_current=False)
            activity_type = self.env.ref("grcbit_bia.mail_activity_type_bia_approval")
            record.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type).action_feedback(feedback=self.env._("BIA returned for correction."))
        return True

    def action_cancel(self):
        self._require_group("grcbit_bia.group_bia_manager", "base.group_system")
        for record in self:
            if record.state not in ("draft", "in_assessment", "pending_review"):
                raise UserError(self.env._("Only an unfinished BIA can be cancelled."))
            record._transition("cancelled", is_current=False)
            activity_type = self.env.ref("grcbit_bia.mail_activity_type_bia_approval")
            record.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type).action_feedback(feedback=self.env._("BIA cancelled."))
        return True

    def action_create_new_version(self):
        self.ensure_one()
        self._require_group("grcbit_bia.group_bia_manager", "base.group_system")
        if self.state not in ("approved", "expired", "superseded"):
            raise UserError(self.env._("A new version requires an approved, expired or superseded BIA."))
        self.env.cr.execute("SELECT id FROM business_process WHERE id = %s FOR UPDATE", [self.process_id.id])
        latest = self.with_context(active_test=False).search([("process_id", "=", self.process_id.id),
                                                             ("company_id", "=", self.company_id.id)], order="version desc", limit=1)
        new = self.copy(default={"version": latest.version + 1, "previous_version_id": self.id})
        scenarios = {line.id: line.copy(default={"analysis_id": new.id}).id for line in self.scenario_ids}
        horizons = {line.id: line.copy(default={"analysis_id": new.id}).id for line in self.horizon_ids}
        for line in self.assessment_ids:
            line.copy(default={"analysis_id": new.id, "scenario_id": scenarios[line.scenario_id.id], "horizon_id": horizons[line.horizon_id.id]})
        for field in ("critical_period_ids", "workaround_ids", "resource_ids", "dependency_ids",
                      "it_relation_ids", "data_relation_ids", "third_party_relation_ids"):
            for line in self[field]:
                line.copy(default={"analysis_id": new.id})
        for line in self.action_ids.filtered(lambda action: action.is_relevant and action.state in ("open", "in_progress")):
            line.copy(default={"analysis_id": new.id})
        return {"type": "ir.actions.act_window", "name": self.env._("BIA"), "res_model": "grc.bia.analysis",
                "res_id": new.id, "views": [(False, "form")], "target": "current"}

    def action_print_bia(self):
        self.ensure_one()
        return self.env.ref("grcbit_bia.action_report_bia").report_action(self)

    @api.model
    def _cron_schedule_reviews(self):
        today = fields.Date.context_today(self)
        analyses = self.search([("state", "=", "approved"), ("next_review_date", "!=", False),
                                ("next_review_date", "<=", today + timedelta(days=30))])
        activity_type = self.env.ref("grcbit_bia.mail_activity_type_bia_due")
        for record in analyses:
            if record.next_review_date < today:
                record._transition("expired", is_current=False)
            if not record.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type):
                user = record.analyst_id.user_id or record.owner_id.user_id
                if user:
                    record.activity_schedule("grcbit_bia.mail_activity_type_bia_due", user_id=user.id,
                                             date_deadline=record.next_review_date,
                                             summary=self.env._("Review BIA %s", record.code))


class GrcBiaLine(models.AbstractModel):
    _name = "grc.bia.line"
    _description = "BIA analysis line"
    _check_company_auto = True

    analysis_id = fields.Many2one("grc.bia.analysis", required=True, ondelete="cascade", index=True, check_company=True)
    company_id = fields.Many2one(related="analysis_id.company_id", store=True, index=True)

    def _check_editable_analysis(self):
        if any(analysis.state not in ("draft", "in_assessment") for analysis in self.mapped("analysis_id")):
            raise UserError(self.env._("Only draft or in-assessment BIA details may be edited."))

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._check_editable_analysis()
        return records

    def write(self, vals):
        action_update = self._name == "grc.bia.action" and set(vals) <= {"state", "completion_date", "evidence"}
        if "analysis_id" in vals and self._name in ("grc.bia.scenario", "grc.bia.time.horizon"):
            field = "scenario_id" if self._name == "grc.bia.scenario" else "horizon_id"
            if self.env["grc.bia.impact.assessment"].search_count([(field, "in", self.ids)]):
                raise ValidationError(self.env._("A scenario or horizon with assessments cannot be moved to another BIA."))
        if not action_update:
            self._check_editable_analysis()
        result = super().write(vals)
        if not action_update:
            self._check_editable_analysis()
        return result

    def unlink(self):
        self._check_editable_analysis()
        return super().unlink()


class GrcBiaScenario(models.Model):
    _name = "grc.bia.scenario"
    _inherit = "grc.bia.line"
    _description = "BIA Interruption Scenario"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    description = fields.Html(required=True, translate=True)
    scenario_type = fields.Selection([
        ("total_unavailability", "Total Unavailability"), ("partial_degradation", "Partial Degradation"),
        ("location_unavailable", "Location Unavailable"), ("key_personnel_unavailable", "Key Personnel Unavailable"),
        ("communication_failure", "Communication Failure"), ("high_demand", "Extraordinary Demand"),
        ("cyber_event", "Cybersecurity Event"), ("other", "Other"),
    ], required=True, default="total_unavailability")
    trigger_condition = fields.Text(translate=True)
    affected_scope = fields.Text(translate=True)
    initial_capacity_percentage = fields.Float()
    is_total_interruption = fields.Boolean(compute="_compute_total_interruption", store=True)
    assumptions = fields.Html(translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    @api.depends("initial_capacity_percentage")
    def _compute_total_interruption(self):
        for record in self:
            record.is_total_interruption = record.initial_capacity_percentage == 0

    @api.constrains("initial_capacity_percentage")
    def _check_capacity(self):
        if any(not 0 <= record.initial_capacity_percentage <= 100 for record in self):
            raise ValidationError(self.env._("Available capacity must be between 0 and 100 percent."))


class GrcBiaTimeHorizon(models.Model):
    _name = "grc.bia.time.horizon"
    _inherit = "grc.bia.line"
    _description = "BIA Time Horizon"
    _rec_name = "label"
    _order = "hours, sequence, id"

    value = fields.Float(required=True)
    unit = fields.Selection(TIME_SELECTION, required=True, default="hours")
    hours = fields.Float(compute="_compute_hours", store=True, index=True)
    label = fields.Char(compute="_compute_label", store=True)
    sequence = fields.Integer(default=10)
    _unique_horizon = models.Constraint("UNIQUE(analysis_id, hours)", "Equivalent time horizons cannot be repeated in the same BIA.")

    @api.depends("value", "unit")
    def _compute_hours(self):
        for record in self:
            record.hours = to_hours(record.value, record.unit)

    @api.depends("value", "unit")
    def _compute_label(self):
        for record in self:
            record.label = self.env._("%(value)s %(unit)s", value=record.value, unit=dict(TIME_SELECTION).get(record.unit, ""))

    @api.constrains("value", "unit")
    def _check_horizon(self):
        if any(record.value <= 0 or record.hours > 24 * 365 for record in self):
            raise ValidationError(self.env._("A time horizon must be greater than zero and at most 365 days."))


class GrcBiaImpactAssessment(models.Model):
    _name = "grc.bia.impact.assessment"
    _inherit = "grc.bia.line"
    _description = "BIA Impact Assessment"
    _rec_name = "category_id"
    _order = "analysis_id, scenario_id, horizon_hours, category_id"

    process_id = fields.Many2one(related="analysis_id.process_id", store=True, index=True)
    scenario_id = fields.Many2one("grc.bia.scenario", required=True, ondelete="cascade", check_company=True)
    category_id = fields.Many2one("grc.bia.impact.category", required=True, ondelete="restrict", check_company=True)
    horizon_id = fields.Many2one("grc.bia.time.horizon", required=True, ondelete="cascade", check_company=True)
    horizon_hours = fields.Float(related="horizon_id.hours", store=True)
    impact_level_id = fields.Many2one("grc.bia.impact.level", required=True, ondelete="restrict", check_company=True)
    impact_score = fields.Integer(related="impact_level_id.score", store=True)
    is_unacceptable = fields.Boolean(related="impact_level_id.is_unacceptable", store=True)
    description = fields.Text(translate=True)
    financial_amount = fields.Monetary()
    currency_id = fields.Many2one(related="company_id.currency_id", store=True)
    assumptions = fields.Text(translate=True)
    evidence = fields.Html(translate=True)
    evaluator_id = fields.Many2one("hr.employee", check_company=True)
    _matrix_unique = models.Constraint("UNIQUE(analysis_id, scenario_id, category_id, horizon_id)", "This assessment already exists.")
    _financial_positive = models.Constraint("CHECK(financial_amount >= 0)", "Financial impact cannot be negative.")

    @api.constrains("analysis_id", "scenario_id", "horizon_id")
    def _check_parent_consistency(self):
        for record in self:
            if record.scenario_id.analysis_id != record.analysis_id or record.horizon_id.analysis_id != record.analysis_id:
                raise ValidationError(self.env._("The scenario and horizon must belong to the same BIA."))


class GrcBiaCriticalPeriod(models.Model):
    _name = "grc.bia.critical.period"
    _inherit = "grc.bia.line"
    _description = "BIA Critical Period"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    period_type = fields.Selection([("daily", "Daily"), ("weekly", "Weekly"), ("monthly", "Monthly"),
                                    ("annual", "Annual"), ("specific", "Specific Dates")], required=True, default="monthly")
    start_date = fields.Date()
    end_date = fields.Date()
    description = fields.Text(required=True, translate=True)
    rto_override_value = fields.Float()
    rto_override_unit = fields.Selection(TIME_SELECTION, default="hours")
    rto_override_hours = fields.Float(compute="_compute_rto", store=True)
    minimum_capacity_override = fields.Float()
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    @api.depends("rto_override_value", "rto_override_unit")
    def _compute_rto(self):
        for record in self:
            record.rto_override_hours = to_hours(record.rto_override_value, record.rto_override_unit)

    @api.constrains("start_date", "end_date", "minimum_capacity_override", "rto_override_value")
    def _check_values(self):
        for record in self:
            if record.start_date and record.end_date and record.end_date < record.start_date:
                raise ValidationError(self.env._("The end date cannot be before the start date."))
            if record.minimum_capacity_override < 0 or record.rto_override_value < 0:
                raise ValidationError(self.env._("Capacity and recovery time cannot be negative."))


class GrcBiaWorkaround(models.Model):
    _name = "grc.bia.workaround"
    _inherit = "grc.bia.line"
    _description = "BIA Alternate Procedure"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    description = fields.Html(required=True, translate=True)
    activation_time_value = fields.Float()
    activation_time_unit = fields.Selection(TIME_SELECTION, default="hours")
    activation_time_hours = fields.Float(compute="_compute_hours", store=True)
    maximum_duration_value = fields.Float()
    maximum_duration_unit = fields.Selection(TIME_SELECTION, default="days")
    maximum_duration_hours = fields.Float(compute="_compute_hours", store=True)
    capacity_percentage = fields.Float()
    limitations = fields.Html(translate=True)
    activation_authority_id = fields.Many2one("hr.employee", check_company=True)
    procedure_document = fields.Binary(attachment=True)
    procedure_filename = fields.Char()
    tested = fields.Boolean()
    last_test_date = fields.Date()
    test_result = fields.Selection([("satisfactory", "Satisfactory"), ("partial", "Partial"), ("failed", "Failed")])
    sequence = fields.Integer(default=10)

    @api.depends("activation_time_value", "activation_time_unit", "maximum_duration_value", "maximum_duration_unit")
    def _compute_hours(self):
        for record in self:
            record.activation_time_hours = to_hours(record.activation_time_value, record.activation_time_unit)
            record.maximum_duration_hours = to_hours(record.maximum_duration_value, record.maximum_duration_unit)

    @api.constrains("capacity_percentage", "activation_time_value", "maximum_duration_value")
    def _check_values(self):
        if any(not 0 <= record.capacity_percentage <= 100 or record.activation_time_value < 0 or record.maximum_duration_value < 0 for record in self):
            raise ValidationError(self.env._("Capacity must be between 0 and 100 and durations cannot be negative."))


class GrcBiaMinimumResource(models.Model):
    _name = "grc.bia.minimum.resource"
    _inherit = "grc.bia.line"
    _description = "BIA Minimum Resource"
    _order = "sequence, id"

    resource_type = fields.Selection([("role", "Role / Personnel"), ("facility", "Facility"), ("equipment", "Non-IT Equipment"),
                                      ("communication", "Communication"), ("document", "Document / Record"), ("general", "General Resource")],
                                     required=True, default="role")
    name = fields.Char(required=True, translate=True)
    quantity = fields.Float(required=True, default=1)
    uom = fields.Char(translate=True)
    required_by_value = fields.Float()
    required_by_unit = fields.Selection(TIME_SELECTION, default="hours")
    required_by_hours = fields.Float(compute="_compute_hours", store=True)
    responsible_id = fields.Many2one("hr.employee", check_company=True)
    source = fields.Char(translate=True)
    notes = fields.Text(translate=True)
    sequence = fields.Integer(default=10)

    @api.depends("required_by_value", "required_by_unit")
    def _compute_hours(self):
        for record in self:
            record.required_by_hours = to_hours(record.required_by_value, record.required_by_unit)

    @api.constrains("quantity", "required_by_value")
    def _check_values(self):
        if any(record.quantity <= 0 or record.required_by_value < 0 for record in self):
            raise ValidationError(self.env._("Quantity must be positive and required-by time cannot be negative."))


class GrcBiaProcessDependency(models.Model):
    _name = "grc.bia.process.dependency"
    _inherit = "grc.bia.line"
    _description = "BIA Process Dependency"
    _order = "sequence, id"

    related_process_id = fields.Many2one("business.process", required=True, ondelete="restrict")
    direction = fields.Selection([("upstream", "Upstream / Input"), ("downstream", "Downstream / Consumer"), ("mutual", "Mutual")], required=True, default="upstream")
    dependency_type = fields.Selection([("mandatory", "Mandatory"), ("important", "Important"), ("supporting", "Supporting")], required=True, default="important")
    description = fields.Text(required=True, translate=True)
    tolerance_value = fields.Float()
    tolerance_unit = fields.Selection(TIME_SELECTION, default="hours")
    tolerance_hours = fields.Float(compute="_compute_hours", store=True)
    workaround = fields.Text(translate=True)
    sequence = fields.Integer(default=10)

    @api.depends("tolerance_value", "tolerance_unit")
    def _compute_hours(self):
        for record in self:
            record.tolerance_hours = to_hours(record.tolerance_value, record.tolerance_unit)

    @api.constrains("analysis_id", "related_process_id")
    def _check_not_self(self):
        if any(record.analysis_id.process_id == record.related_process_id for record in self):
            raise ValidationError(self.env._("A process cannot depend on itself."))


class GrcBiaAction(models.Model):
    _name = "grc.bia.action"
    _inherit = ["grc.bia.line", "mail.thread", "mail.activity.mixin"]
    _description = "BIA Improvement Action"
    _order = "due_date, priority desc, id"

    name = fields.Char(required=True, tracking=True, translate=True)
    description = fields.Html(required=True, translate=True)
    responsible_id = fields.Many2one("hr.employee", required=True, check_company=True, tracking=True)
    due_date = fields.Date(required=True, tracking=True)
    priority = fields.Selection([("0", "Normal"), ("1", "High"), ("2", "Very High"), ("3", "Critical")], default="0", tracking=True)
    state = fields.Selection([("open", "Open"), ("in_progress", "In Progress"), ("done", "Done"), ("cancelled", "Cancelled")], required=True, default="open", tracking=True)
    source = fields.Selection([("gap", "BIA Gap"), ("workaround", "Alternate Procedure"), ("resource", "Minimum Resource"),
                               ("dependency", "Dependency"), ("approval", "Approval Condition"), ("other", "Other")], default="gap")
    is_relevant = fields.Boolean(default=True)
    completion_date = fields.Date(readonly=True, copy=False)
    evidence = fields.Html(translate=True)

    def action_start(self):
        self.filtered(lambda action: action.state == "open").write({"state": "in_progress"})

    def action_done(self):
        self.write({"state": "done", "completion_date": fields.Date.context_today(self)})

    def action_cancel(self):
        self.write({"state": "cancelled"})


class GrcBiaItRelation(models.Model):
    _name = "grc.bia.it.relation"
    _inherit = "grc.bia.line"
    _description = "BIA IT System Relation"
    _order = "recovery_priority, id"

    it_inventory_id = fields.Many2one("it.inventory", required=True, ondelete="restrict")
    role = fields.Char(required=True, translate=True)
    criticality = fields.Selection([("low", "Low"), ("medium", "Medium"), ("high", "High"), ("critical", "Critical")], default="high", required=True)
    minimum_requirement = fields.Text(translate=True)
    recovery_priority = fields.Integer(default=10)
    required_by_value = fields.Float()
    required_by_unit = fields.Selection(TIME_SELECTION, default="hours")
    required_by_hours = fields.Float(compute="_compute_hours", store=True)
    workaround = fields.Text(translate=True)
    _unique_system = models.Constraint("UNIQUE(analysis_id, it_inventory_id)", "The IT system is already linked to this BIA.")

    @api.depends("required_by_value", "required_by_unit")
    def _compute_hours(self):
        for record in self:
            record.required_by_hours = to_hours(record.required_by_value, record.required_by_unit)


class GrcBiaDataRelation(models.Model):
    _name = "grc.bia.data.relation"
    _inherit = "grc.bia.line"
    _description = "BIA Data Asset Relation"
    _order = "recovery_priority, id"

    data_inventory_id = fields.Many2one("data.inventory", required=True, ondelete="restrict")
    role = fields.Char(required=True, translate=True)
    criticality = fields.Selection([("low", "Low"), ("medium", "Medium"), ("high", "High"), ("critical", "Critical")], default="high", required=True)
    minimum_requirement = fields.Text(translate=True)
    recovery_priority = fields.Integer(default=10)
    required_by_value = fields.Float()
    required_by_unit = fields.Selection(TIME_SELECTION, default="hours")
    required_by_hours = fields.Float(compute="_compute_hours", store=True)
    notes = fields.Text(translate=True)
    _unique_data = models.Constraint("UNIQUE(analysis_id, data_inventory_id)", "The data asset is already linked to this BIA.")

    @api.depends("required_by_value", "required_by_unit")
    def _compute_hours(self):
        for record in self:
            record.required_by_hours = to_hours(record.required_by_value, record.required_by_unit)


class GrcBiaThirdPartyRelation(models.Model):
    _name = "grc.bia.third.party.relation"
    _inherit = "grc.bia.line"
    _description = "BIA Third Party Relation"
    _order = "recovery_priority, id"

    third_party_id = fields.Many2one("third.party", required=True, ondelete="restrict")
    service = fields.Char(required=True, translate=True)
    criticality = fields.Selection([("low", "Low"), ("medium", "Medium"), ("high", "High"), ("critical", "Critical")], default="high", required=True)
    minimum_service_level = fields.Text(translate=True)
    recovery_priority = fields.Integer(default=10)
    required_by_value = fields.Float()
    required_by_unit = fields.Selection(TIME_SELECTION, default="hours")
    required_by_hours = fields.Float(compute="_compute_hours", store=True)
    alternate_supplier = fields.Char(translate=True)
    notes = fields.Text(translate=True)
    _unique_vendor = models.Constraint("UNIQUE(analysis_id, third_party_id)", "The third party is already linked to this BIA.")

    @api.depends("required_by_value", "required_by_unit")
    def _compute_hours(self):
        for record in self:
            record.required_by_hours = to_hours(record.required_by_value, record.required_by_unit)


class GrcBiaStateHistory(models.Model):
    _name = "grc.bia.state.history"
    _description = "BIA State History"
    _order = "changed_on desc, id desc"
    _check_company_auto = True

    analysis_id = fields.Many2one("grc.bia.analysis", required=True, ondelete="cascade", check_company=True, index=True)
    company_id = fields.Many2one(related="analysis_id.company_id", store=True, index=True)
    from_state = fields.Selection(BIA_STATE_SELECTION)
    to_state = fields.Selection(BIA_STATE_SELECTION, required=True)
    changed_by_id = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, ondelete="restrict")
    changed_on = fields.Datetime(required=True, default=fields.Datetime.now)
    notes = fields.Text(translate=True)
