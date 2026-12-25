/** @odoo-module **/

import { Component, onWillStart, useEffect, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { complianceBand, heatColors, severityColor } from "./dashboard_colors";
import { user } from "@web/core/user";

const DETAIL_LIMIT = 10;

export class ExecutiveDashboard extends Component {
    static template = "grcbit_dashboard.ExecutiveDashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.action = useService("action");
        this.state = useState({
            access: { risk: false, compliance: false, isms: false },
            filters: { classification: "", assessment: "", company: "" },
            data: null,
            loading: true,
            error: false,
            heatmapView: "residual",
            selection: null,
            complianceFilters: { version: "", progress: "" },
            complianceData: null,
            complianceLoading: true,
            complianceError: false,
            complianceSelected: false,
            ismsFilters: { category: "" },
            ismsData: null,
            ismsLoading: true,
            ismsError: false,
        });
        this.rootRef = useRef("root");
        this.detailRef = useRef("detail");
        useEffect(
            (key) => {
                if (key) {
                    this.detailRef.el?.scrollIntoView({ behavior: "smooth", block: "nearest" });
                }
            },
            () => [this.state.selection?.loading === false && this.state.selection.key]
        );
        this.requestId = 0;
        this.detailRequestId = 0;
        this.complianceRequestId = 0;
        this.ismsRequestId = 0;
        onWillStart(async () => {
            const [risk, compliance, isms] = await Promise.all([
                user.hasGroup("grcbit_base.group_risk_management"),
                user.hasGroup("grcbit_base.group_compliance"),
                user.hasGroup("grcbit_base.group_isms"),
            ]);
            this.state.access = { risk, compliance, isms };
            await Promise.all([
                ...(risk ? [this.load()] : []),
                ...(compliance ? [this.loadCompliance()] : []),
                ...(isms ? [this.loadIsms()] : []),
            ]);
        });
    }

    async load() {
        const requestId = ++this.requestId;
        this.state.loading = true;
        this.clearSelection();
        this.state.error = false;
        try {
            const data = await this.orm.call("risk.factor", "get_executive_risk_dashboard", [], {
                classification_id: Number(this.state.filters.classification) || false,
                assessment_type: this.state.filters.assessment || false,
                company_risk_id: Number(this.state.filters.company) || false,
            });
            if (requestId === this.requestId) {
                this.state.data = data;
            }
        } catch (error) {
            if (requestId === this.requestId) {
                this.state.data = null;
                this.state.error = true;
                this.notification.add(_t("Unable to load the risk dashboard."), { type: "danger" });
            }
        } finally {
            if (requestId === this.requestId) {
                this.state.loading = false;
            }
        }
    }

    clearFilters() {
        Object.assign(this.state.filters, { classification: "", assessment: "", company: "" });
        this.load();
    }

    get hasRiskFilters() {
        return Object.values(this.state.filters).some(Boolean);
    }

    setHeatmapView(view) {
        if (view !== this.state.heatmapView) {
            this.state.heatmapView = view;
            this.clearSelection();
        }
    }

    clearSelection() {
        this.detailRequestId++;
        this.state.selection = null;
    }

    /** Show the risks behind a cell, bar or indicator; selecting it again closes the panel. */
    async selectRisks({ key, title, ids }) {
        if (!ids.length) {
            return;
        }
        if (this.state.selection?.key === key) {
            this.clearSelection();
            return;
        }
        const requestId = ++this.detailRequestId;
        this.state.selection = { key, title, ids, records: [], loading: true, error: false };
        let records = [];
        let error = false;
        try {
            records = await this.orm.searchRead(
                "risk.factor",
                [["id", "in", ids]],
                [
                    "risk_id", "name", "responsible", "inherent_risk_display", "inherent_risk_value",
                    "residual_risk_display", "residual_risk_value",
                ],
                { limit: DETAIL_LIMIT }
            );
        } catch {
            error = true;
        }
        if (requestId === this.detailRequestId) {
            Object.assign(this.state.selection, { records, error, loading: false });
        }
    }

    openRecords(model, name, ids) {
        return this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: model,
            views: [[false, "list"], [false, "form"]],
            domain: [["id", "in", ids]],
            target: "current",
        });
    }

    openRisk(id) {
        return this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "risk.factor",
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    async loadCompliance() {
        const requestId = ++this.complianceRequestId;
        this.state.complianceLoading = true;
        this.state.complianceError = false;
        try {
            const data = await this.orm.call("compliance.version", "get_executive_compliance_dashboard", [], {
                version_id: Number(this.state.complianceFilters.version) || false,
                progress: this.state.complianceFilters.progress || false,
            });
            if (requestId === this.complianceRequestId) {
                this.state.complianceData = data;
            }
        } catch (error) {
            if (requestId === this.complianceRequestId) {
                this.state.complianceData = null;
                this.state.complianceError = true;
                this.notification.add(_t("Unable to load the compliance dashboard."), { type: "danger" });
            }
        } finally {
            if (requestId === this.complianceRequestId) {
                this.state.complianceLoading = false;
            }
        }
    }

    onComplianceFilterChange(event) {
        this.state.complianceFilters[event.target.name] = event.target.value;
        this.loadCompliance();
    }

    async loadIsms() {
        const requestId = ++this.ismsRequestId;
        this.state.ismsLoading = true;
        this.state.ismsError = false;
        try {
            const data = await this.orm.call("risk.factor", "get_executive_isms_dashboard", [], {
                category_id: Number(this.state.ismsFilters.category) || false,
            });
            if (requestId === this.ismsRequestId) {
                this.state.ismsData = data;
            }
        } catch (error) {
            if (requestId === this.ismsRequestId) {
                this.state.ismsData = null;
                this.state.ismsError = true;
                this.notification.add(_t("Unable to load the ISMS dashboard."), { type: "danger" });
            }
        } finally {
            if (requestId === this.ismsRequestId) {
                this.state.ismsLoading = false;
            }
        }
    }

    onIsmsFilterChange(event) {
        this.state.ismsFilters[event.target.name] = event.target.value;
        this.loadIsms();
    }

    get ismsMetrics() {
        return [
            { key: "control_status", label: _t("Control status") },
            { key: "control_coverage_percentage", label: _t("Control coverage") },
            { key: "iso_control_design", label: _t("Control design") },
            { key: "iso_control_effectiveness", label: _t("Control effectiveness") },
        ];
    }

    selectCompliance(id) {
        this.state.complianceSelected = this.state.complianceSelected === id ? false : id;
    }

    get complianceDetail() {
        return this.assessedVersions.find((row) => row.id === this.state.complianceSelected);
    }

    get assessedVersions() {
        return this.state.complianceData.rows.filter((row) => row.percentage !== null);
    }

    get emptyVersions() {
        return this.state.complianceData.rows.filter((row) => row.percentage === null);
    }

    get complianceBands() {
        return [
            { key: "low", label: _t("Below 50%") },
            { key: "medium", label: _t("50% to below 75%") },
            { key: "high", label: _t("75% to below 100%") },
            { key: "complete", label: _t("100%") },
        ].map((band) => ({ ...band, color: complianceBand(band.key) }));
    }

    complianceColor(percentage) {
        return complianceBand(percentage);
    }

    /** Whole percentages for display; an incomplete score is never shown as 100%. */
    formatPercentage(percentage) {
        return `${percentage < 100 ? Math.min(99, Math.round(percentage)) : 100}%`;
    }

    versionTooltip(row) {
        return _t("%(name)s: %(percentage)s%, %(pending)s requirements pending", {
            name: row.name, percentage: row.percentage, pending: row.total - row.covered,
        });
    }

    levelRank(id) {
        return this.state.data.levels.findIndex((level) => level.id === id);
    }

    levelColor(id) {
        return severityColor(this.levelRank(id), this.state.data.levels.length);
    }

    valueColor(value) {
        // risk.level values are the 1-based position in the severity scale.
        return severityColor(value - 1, this.state.data.levels.length);
    }

    /** Risk ids whose (inherent, residual) pair satisfies the predicate. */
    riskIds(predicate) {
        return this.state.data.counts.filter(predicate).flatMap((item) => item.risk_ids);
    }

    get heatmap() {
        return this.state.heatmapView === "residual" ? this.residualHeatmap : this.ratingHeatmap;
    }

    get residualHeatmap() {
        const { levels, counts } = this.state.data;
        const unknown = _t("Unknown");
        const unassessed = _t("Not assessed / unknown");
        const ids = new Map(counts.map((item) => [
            `${item.inherent_id || 0}:${item.residual_id || 0}`, item.risk_ids,
        ]));
        return this.buildHeatmap({
            view: "residual",
            corner: _t("Residual / Inherent"),
            caption: _t("Rows: residual risk. Columns: inherent risk. Color shows residual severity; stronger color means more risks."),
            rows: [...levels].reverse().concat([{ id: 0, name: unassessed }]),
            columns: [...levels, { id: 0, name: unknown }],
            cell: (row, column) => ({
                ids: ids.get(`${column.id}:${row.id}`) || [],
                level: row.id,
                title: _t("Residual: %(residual)s, inherent: %(inherent)s", {
                    residual: row.name, inherent: column.name,
                }),
            }),
        });
    }

    get ratingHeatmap() {
        const { impacts, probabilities, cells } = this.state.data.matrix;
        const byRating = new Map(cells.map((cell) => [`${cell.impact_id}:${cell.probability_id}`, cell]));
        return this.buildHeatmap({
            view: "rating",
            corner: _t("Impact / Probability"),
            caption: _t("Rows: impact. Columns: probability. Color shows the configured inherent risk level; stronger color means more risks."),
            rows: [...impacts].reverse(),
            columns: probabilities,
            cell: (row, column) => {
                const cell = byRating.get(`${row.id}:${column.id}`);
                return {
                    ids: cell.risk_ids,
                    level: cell.level_id,
                    title: _t("Impact: %(impact)s, probability: %(probability)s", {
                        impact: row.name, probability: column.name,
                    }),
                };
            },
        });
    }

    buildHeatmap({ view, corner, caption, rows, columns, cell }) {
        const matrix = rows.map((row) => columns.map((column) => cell(row, column)));
        const max = Math.max(1, ...matrix.flat().map((item) => item.ids.length));
        const total = (items) => items.reduce((sum, item) => sum + item.ids.length, 0);
        return {
            corner,
            caption,
            columns: columns.map((column, index) => ({
                ...column, total: total(matrix.map((items) => items[index])),
            })),
            total: total(matrix.flat()),
            rows: rows.map((row, index) => ({
                ...row,
                total: total(matrix[index]),
                cells: matrix[index].map((item, position) => {
                    const count = item.ids.length;
                    const { background, text } = heatColors(this.levelColor(item.level), count / max);
                    return {
                        ...item,
                        id: columns[position].id,
                        key: `${view}:${row.id}:${columns[position].id}`,
                        count,
                        style: `background-color: ${background}; color: ${text}`,
                        label: _t("%(title)s. Risks: %(count)s", { title: item.title, count }),
                    };
                }),
            })),
        };
    }

    get distribution() {
        const { levels } = this.state.data;
        const rows = [...levels].reverse().concat([{ id: false, name: _t("Not assessed / unknown") }]).map((level) => ({
            ...level,
            color: this.levelColor(level.id),
            series: [
                { key: "inherent", label: _t("Inherent"), ids: this.riskIds((item) => item.inherent_id === level.id) },
                { key: "residual", label: _t("Residual"), ids: this.riskIds((item) => item.residual_id === level.id) },
            ],
        }));
        const max = Math.max(1, ...rows.flatMap((row) => row.series.map((series) => series.ids.length)));
        return rows.map((row) => ({
            ...row,
            series: row.series.map((series) => ({
                ...series,
                selection: `distribution:${series.key}:${row.id || 0}`,
                title: `${series.label}: ${row.name}`,
                count: series.ids.length,
                width: (series.ids.length * 100) / max,
            })),
        }));
    }

    get indicators() {
        return [
            ...(this.state.access.risk && this.state.data ? this.riskIndicators : []),
            ...(this.state.access.compliance && this.state.complianceData ? [this.complianceIndicator] : []),
            ...(this.state.access.isms && this.state.ismsData?.available ? [this.ismsIndicator] : []),
        ];
    }

    get riskIndicators() {
        const { levels, total } = this.state.data;
        const share = (ids, base) => (base ? this.formatPercentage((ids.length * 100) / base) : "0%");
        const top = levels.slice(levels.length > 3 ? -2 : -1);
        const topIds = top.map((level) => level.id);
        const severe = this.riskIds((item) => topIds.includes(item.residual_id));
        const unassessed = this.riskIds((item) => !item.residual_id);
        const compared = this.riskIds((item) => item.residual_id && item.inherent_id);
        const reduced = this.riskIds(
            (item) => item.residual_id && item.inherent_id
                && this.levelRank(item.residual_id) < this.levelRank(item.inherent_id)
        );
        return [
            {
                key: "total", label: _t("Approved risks"), value: total, ids: this.riskIds(() => true),
                hint: _t("Active and approved risk factors"),
            },
            {
                key: "severe", label: _t("Residual risk: %s", top.map((level) => level.name).join(" / ")),
                value: severe.length, ids: severe, tone: severe.length ? "danger" : "",
                hint: _t("%s of approved risks", share(severe, total)),
            },
            {
                key: "unassessed", label: _t("Residual not assessed"), value: unassessed.length, ids: unassessed,
                tone: unassessed.length ? "warning" : "",
                hint: _t("%s of approved risks", share(unassessed, total)),
            },
            {
                key: "reduced", label: _t("Reduced by controls"),
                value: compared.length ? share(reduced, compared.length) : "–", ids: reduced,
                hint: _t("%(count)s of %(total)s assessed risks", { count: reduced.length, total: compared.length }),
            },
        ];
    }

    get complianceIndicator() {
        const rows = this.state.complianceData.rows;
        const total = rows.reduce((sum, row) => sum + row.total, 0);
        const covered = rows.reduce((sum, row) => sum + row.covered, 0);
        return {
            key: "compliance", label: _t("Compliance"),
            value: total ? this.formatPercentage((covered * 100) / total) : "–",
            hint: _t("%(covered)s of %(total)s requirements covered", { covered, total }),
        };
    }

    get ismsIndicator() {
        const rows = this.state.ismsData.rows.filter((row) => row.total);
        const total = rows.reduce((sum, row) => sum + row.total, 0);
        const score = rows.reduce((sum, row) => sum + row.iso_control_effectiveness * row.total, 0);
        return {
            key: "isms", label: _t("Control effectiveness"),
            value: total ? this.formatPercentage(score / total) : "–",
            hint: _t("Average of %s applicable statements", total),
        };
    }

    onIndicatorClick(indicator) {
        if (indicator.ids) {
            this.selectRisks({ key: `indicator:${indicator.key}`, title: indicator.label, ids: indicator.ids });
        } else {
            this.rootRef.el.querySelector(`.o_grc_${indicator.key}`)?.scrollIntoView({ behavior: "smooth" });
        }
    }
}

registry.category("actions").add("grcbit_dashboard.executive", ExecutiveDashboard);
