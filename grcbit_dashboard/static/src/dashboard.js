/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { user } from "@web/core/user";

export class ExecutiveDashboard extends Component {
    static template = "grcbit_dashboard.ExecutiveDashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.state = useState({
            access: { risk: false, compliance: false, isms: false },
            filters: { classification: "", assessment: "", company: "" },
            data: null,
            loading: true,
            error: false,
            complianceFilters: { version: "", progress: "" },
            complianceData: null,
            complianceLoading: true,
            complianceError: false,
            ismsFilters: { category: "" },
            ismsData: null,
            ismsLoading: true,
            ismsError: false,
        });
        this.requestId = 0;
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

    onFilterChange(event) {
        this.state.filters[event.target.name] = event.target.value;
        this.load();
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

    complianceColor(percentage) {
        return `hsl(${percentage * 1.2}, 68%, 40%)`;
    }

    get rows() {
        const data = this.state.data;
        const levels = data.levels;
        const counts = new Map(data.counts.map((item) => [
            `${item.inherent_id || 0}:${item.residual_id || 0}`, item.count,
        ]));
        const residuals = [...levels].reverse().concat([{ id: false, name: _t("Not assessed / unknown") }]);
        const inherents = [...levels, { id: false, name: _t("Unknown") }];
        const colors = ["#d9ead3", "#fff2cc", "#fce5cd", "#f4cccc", "#e06666"];
        return residuals.map((residual) => ({
            ...residual,
            cells: inherents.map((inherent) => {
                const rank = levels.findIndex((level) => level.id === residual.id);
                const colorIndex = levels.length > 1
                    ? Math.round(rank * (colors.length - 1) / (levels.length - 1))
                    : colors.length - 1;
                return {
                    id: inherent.id || 0,
                    count: counts.get(`${inherent.id || 0}:${residual.id || 0}`) || 0,
                    color: rank < 0 ? "#e9ecef" : colors[colorIndex],
                };
            }),
        }));
    }
}

registry.category("actions").add("grcbit_dashboard.executive", ExecutiveDashboard);
