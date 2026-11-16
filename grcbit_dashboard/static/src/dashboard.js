/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";

export class ExecutiveDashboard extends Component {
    static template = "grcbit_dashboard.ExecutiveDashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.state = useState({
            filters: { classification: "", assessment: "", company: "" },
            data: null,
            loading: true,
            error: false,
        });
        this.requestId = 0;
        onWillStart(() => this.load());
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
