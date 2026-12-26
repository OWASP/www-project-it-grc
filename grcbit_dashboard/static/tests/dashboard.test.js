import { expect, test } from "@odoo/hoot";
import { click, queryAll, queryAllTexts, queryOne, select } from "@odoo/hoot-dom";
import { animationFrame } from "@odoo/hoot-mock";
import { allowTranslations, mountWithCleanup, patchWithCleanup } from "@web/../tests/web_test_helpers";
import { user } from "@web/core/user";
import { ExecutiveDashboard } from "../src/dashboard";
import { complianceBand, heatColors, severityColor } from "../src/dashboard_colors";

const ALL_GROUPS = ["risk_management", "compliance", "isms"];
const EMPTY_OPTIONS = { classifications: [], assessment_types: [], company_risks: [] };

function levels(size) {
    return Array.from({ length: size }, (_, i) => ({ id: i + 1, name: `Level ${i + 1}` }));
}

function riskData(values = {}) {
    const counts = (values.counts || []).map((item) => ({ ...item, count: item.risk_ids.length }));
    return {
        options: EMPTY_OPTIONS,
        levels: levels(5),
        matrix: { impacts: [], probabilities: [], cells: [] },
        total: counts.reduce((sum, item) => sum + item.count, 0),
        ...values,
        counts,
    };
}

function version(id, percentage, values = {}) {
    return {
        id, name: `Version ${id}`, percentage, covered: 0, total: percentage === null ? 0 : 1,
        pending_ids: [], objectives: [], ...values,
    };
}

async function mountDashboard({ groups = ALL_GROUPS, risk, compliance, isms, searchRead } = {}) {
    allowTranslations();
    const allowed = groups.map((group) => `grcbit_base.group_${group}`);
    patchWithCleanup(user, { hasGroup: async (group) => allowed.includes(group) });
    const calls = [];
    const actions = [];
    const reply = (source, fallback, kwargs) =>
        (typeof source === "function" ? source(kwargs) : source) || fallback;
    const orm = {
        async call(model, method, args, kwargs) {
            calls.push({ method, kwargs });
            if (method === "get_executive_risk_dashboard") {
                return reply(risk, riskData(), kwargs);
            }
            if (method === "get_executive_isms_dashboard") {
                return reply(isms, { available: false }, kwargs);
            }
            return reply(compliance, { options: [], rows: [] }, kwargs);
        },
        async searchRead(model, domain) {
            calls.push({ method: "searchRead", model, domain });
            return searchRead ? searchRead(domain) : [];
        },
    };
    await mountWithCleanup(ExecutiveDashboard, {
        env: {
            services: {
                orm,
                notification: { add() {} },
                action: { doAction: async (action) => actions.push(action) },
            },
        },
        noMainContainer: true,
    });
    return { calls, actions };
}

function follows(first, second) {
    return Boolean(first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING);
}

test("heat map colors combine severity and concentration", async () => {
    await mountDashboard({
        risk: riskData({
            counts: [
                { inherent_id: 5, residual_id: 5, risk_ids: [1, 2, 3, 4] },
                { inherent_id: 5, residual_id: 1, risk_ids: [5] },
                { inherent_id: 1, residual_id: false, risk_ids: [6] },
            ],
        }),
    });
    expect(".o_grc_heatmap tbody tr").toHaveCount(6);
    const cell = (row, column) =>
        queryOne(`.o_grc_heatmap tbody tr:nth-child(${row}) td:nth-child(${column + 1}) button`);
    expect(cell(1, 5).textContent).toBe("4");
    expect(getComputedStyle(cell(1, 5)).backgroundColor).toBe("rgb(220, 53, 69)");
    expect(cell(1, 5).disabled).toBe(false);
    expect(cell(1, 1).disabled).toBe(true);
    expect(getComputedStyle(cell(1, 1)).backgroundColor).toBe(heatColors("#dc3545", 0).background);
    expect(cell(5, 5).textContent).toBe("1");
    expect(getComputedStyle(cell(5, 5)).backgroundColor).toBe(heatColors("#198754", 0.25).background);
    expect(getComputedStyle(cell(6, 1)).backgroundColor).toBe(heatColors("#adb5bd", 0.25).background);
    expect(queryAllTexts(".o_grc_heatmap tfoot td")).toEqual(["1", "0", "0", "0", "5", "0", "6"]);
    expect(queryAllTexts(".o_grc_heatmap tbody tr:first-child .o_grc_heat_total")).toEqual(["4"]);
});

test("color scales keep their ends for any number of levels", () => {
    expect(severityColor(-1, 5)).toBe("#adb5bd");
    expect(severityColor(0, 3)).toBe("#198754");
    expect(severityColor(2, 3)).toBe("#dc3545");
    expect(severityColor(0, 1)).toBe("#dc3545");
    expect([0, 49.99, 50, 75, 99.99, 100].map((value) => complianceBand(value))).toEqual(
        ["low", "low", "medium", "high", "high", "complete"].map((band) => complianceBand(band))
    );
    expect(heatColors("#90ee90", 1).text).toBe("#212529");
    expect(heatColors("#198754", 1).text).toBe("#ffffff");
});

test("the impact view uses the configured inherent level", async () => {
    await mountDashboard({
        risk: riskData({
            matrix: {
                impacts: [{ id: 11, name: "Minor" }, { id: 12, name: "Major" }],
                probabilities: [{ id: 21, name: "Rare" }],
                cells: [
                    { impact_id: 11, probability_id: 21, level_id: 1, risk_ids: [] },
                    { impact_id: 12, probability_id: 21, level_id: 5, risk_ids: [7, 8] },
                ],
            },
        }),
    });
    await click("[data-view='rating']");
    await animationFrame();
    expect(queryAllTexts(".o_grc_heatmap tbody th")).toEqual(["Major", "Minor"]);
    const cell = queryOne(".o_grc_heatmap tbody tr:first-child button");
    expect(cell.textContent).toBe("2");
    expect(getComputedStyle(cell).backgroundColor).toBe("rgb(220, 53, 69)");
});

test("selecting a cell lists its risks and opens them", async () => {
    const { calls, actions } = await mountDashboard({
        risk: riskData({ counts: [{ inherent_id: 5, residual_id: 4, risk_ids: [31, 32] }] }),
        searchRead: () => [{
            id: 31, risk_id: "R-31", name: "Ransomware", responsible: [2, "Ana"],
            inherent_risk_display: "Critical", inherent_risk_value: 5,
            residual_risk_display: "High", residual_risk_value: 4,
        }],
    });
    const cell = ".o_grc_heat_cell:not(:disabled)";
    await click(cell);
    await animationFrame();
    expect(calls.at(-1).domain).toEqual([["id", "in", [31, 32]]]);
    expect(".o_grc_detail tbody tr").toHaveCount(1);
    expect(queryOne(".o_grc_detail tbody").textContent).toInclude("Ransomware");
    await click(".o_grc_open_list");
    await click(".o_grc_detail tbody button");
    expect(actions[0].domain).toEqual([["id", "in", [31, 32]]]);
    expect(actions[0].res_model).toBe("risk.factor");
    expect(actions[1].res_id).toBe(31);
    await click(cell);
    await animationFrame();
    expect(".o_grc_detail").toHaveCount(0);
});

test("changing a filter reloads with its new value and clearing resets it", async () => {
    const { calls } = await mountDashboard({
        groups: ["risk_management"],
        risk: riskData({
            options: { ...EMPTY_OPTIONS, company_risks: [{ id: 9, name: "Strategic" }] },
            counts: [{ inherent_id: 5, residual_id: 4, risk_ids: [31] }],
        }),
    });
    await click(".o_grc_heat_cell:not(:disabled)");
    await animationFrame();
    await select("9", { target: "select[name='company']" });
    await animationFrame();
    expect(calls.at(-1).kwargs.company_risk_id).toBe(9);
    expect(".o_grc_detail").toHaveCount(0);
    await click(".o_grc_clear_filters");
    await animationFrame();
    expect(calls.at(-1).kwargs.company_risk_id).toBe(false);
    expect(queryOne("select[name='company']").value).toBe("");
    expect(".o_grc_clear_filters").toHaveCount(0);
});

test("indicators summarize the loaded data", async () => {
    await mountDashboard({
        risk: riskData({
            counts: [
                { inherent_id: 5, residual_id: 5, risk_ids: [1] },
                { inherent_id: 5, residual_id: 2, risk_ids: [2, 3] },
                { inherent_id: 3, residual_id: false, risk_ids: [4] },
            ],
        }),
        compliance: { options: [], rows: [version(1, 25, { covered: 1, total: 4 }), version(2, null)] },
    });
    const value = (key) => queryOne(`[data-indicator='${key}'] .o_grc_indicator_value`).textContent;
    expect(["total", "severe", "unassessed", "reduced", "compliance"].map(value))
        .toEqual(["4", "1", "1", "67%", "25%"]);
    expect("[data-indicator='isms']").toHaveCount(0);
});

test("compliance gauges reflect their scores and show details on selection", async () => {
    const { actions } = await mountDashboard({
        compliance: {
            options: [],
            rows: [
                version(1, 0), version(2, 25), version(3, 50),
                version(4, 99.99, {
                    total: 10, covered: 9, pending_ids: [77],
                    objectives: [{ id: 5, name: "Objective A", total: 10, covered: 9 }],
                }),
                version(5, 100), version(6, null),
            ],
        },
    });
    const gauges = queryAll(".o_grc_compliance_gauge[role='progressbar']");
    expect(gauges.map((gauge) => gauge.getAttribute("aria-valuenow"))).toEqual(["0", "25", "50", "99.99", "100"]);
    expect(queryAllTexts(".o_grc_gauge_text")).toEqual(["0%", "25%", "50%", "99%", "100%"]);
    expect(gauges[0].querySelector(".o_grc_gauge_value")).toBe(null);
    expect(gauges[1].querySelector(".o_grc_gauge_value").getAttribute("stroke")).toBe(complianceBand("low"));
    expect(queryAllTexts(".o_grc_empty_versions .badge")).toEqual(["Version 6"]);

    await click(".o_grc_compliance_card:nth-child(4)");
    await animationFrame();
    expect(queryOne(".o_grc_compliance_detail").textContent).toInclude("Objective A");
    await click(".o_grc_open_pending");
    expect(actions[0].domain).toEqual([["id", "in", [77]]]);
});

test("sections keep the order title, filter, chart and explanation", async () => {
    await mountDashboard({ compliance: { options: [], rows: [version(1, 50)] } });
    expect(queryAll(".o_grc_dashboard h1")).toHaveCount(0);
    for (const [section, filter, chart] of [
        [".o_grc_risk", "classification", ".o_grc_heatmap"],
        [".o_grc_compliance", "version", ".o_grc_compliance_chart"],
    ]) {
        const parts = [
            queryOne(`${section} h2`),
            queryOne(`${section} select[name='${filter}']`),
            queryOne(`${section} ${chart}`),
            queryOne(`${section} > .o_grc_note:last-child`),
        ];
        for (let index = 1; index < parts.length; index++) {
            expect(follows(parts[index - 1], parts[index])).toBe(true);
        }
    }
});

test("the five-level heat map fits in a short desktop viewport", async () => {
    await mountDashboard({
        risk: riskData({
            options: { ...EMPTY_OPTIONS, company_risks: [{ id: 1, name: "A long strategic risk name" }] },
        }),
    });
    const dashboard = queryOne(".o_grc_dashboard");
    dashboard.style.width = "1366px";
    dashboard.style.height = "539px";
    const lastRow = queryOne(".o_grc_heatmap tbody tr:last-child");
    expect(lastRow.getBoundingClientRect().bottom <= dashboard.getBoundingClientRect().bottom).toBe(true);
});

test("risk heat map does not collapse in an Odoo action with many compliance versions", async () => {
    await mountDashboard({
        compliance: { options: [], rows: Array.from({ length: 12 }, (_, i) => version(i + 1, 50)) },
    });
    const dashboard = queryOne(".o_grc_dashboard");
    dashboard.style.cssText = "display: flex; flex-direction: column; width: 811px; height: 595px";
    const scroll = queryOne(".o_grc_risk .table-responsive");
    const table = queryOne(".o_grc_heatmap");
    expect(scroll.getBoundingClientRect().height >= table.getBoundingClientRect().height).toBe(true);
    expect(dashboard.scrollHeight > dashboard.clientHeight).toBe(true);
    dashboard.scrollTop = dashboard.scrollHeight;
    expect(dashboard.scrollTop > 0).toBe(true);

    dashboard.style.width = "320px";
    expect(scroll.scrollWidth > scroll.clientWidth).toBe(true);
    const chart = queryOne(".o_grc_compliance_chart");
    expect(chart.scrollWidth <= chart.clientWidth).toBe(true);
});

test("ISMS section shows four averages per category after its filter", async () => {
    const rows = [
        { id: 1, name: "Category A", total: 2, statement_ids: [3, 4], control_status: 12.5,
            control_coverage_percentage: 50, iso_control_design: 30, iso_control_effectiveness: 40 },
        { id: 2, name: "Category B", total: 0, statement_ids: [], control_status: null,
            control_coverage_percentage: null, iso_control_design: null, iso_control_effectiveness: null },
    ];
    const { calls, actions } = await mountDashboard({
        isms: ({ category_id }) => ({
            available: true,
            options: [{ id: 1, name: "Category A" }, { id: 2, name: "Category B" }],
            rows: category_id ? rows.filter((row) => row.id === category_id) : rows,
        }),
    });
    const section = queryOne(".o_grc_isms");
    const filter = section.querySelector("select[name='category']");
    const chart = section.querySelector(".o_grc_isms_chart");
    expect(section.querySelector("h2").textContent).toBe("ISMS ISO27002 Controls");
    expect(follows(filter, chart)).toBe(true);
    expect(follows(chart, section.querySelector(".o_grc_note"))).toBe(true);
    expect(section.querySelectorAll(".o_grc_isms_category").length).toBe(2);
    expect([...chart.querySelectorAll("[role='progressbar']")].map((node) => node.getAttribute("aria-valuenow")))
        .toEqual(["12.5", "50", "30", "40"]);
    expect(section.querySelectorAll(".o_grc_meter_empty").length).toBe(4);
    await click(".o_grc_open_statements:not(:disabled)");
    expect(actions[0].domain).toEqual([["id", "in", [3, 4]]]);
    await select("2", { target: filter });
    await animationFrame();
    expect(calls.at(-1).kwargs.category_id).toBe(2);
    expect(queryAllTexts(".o_grc_isms_category h3")).toEqual(["Category B"]);
});

for (const [label, groups, expected] of [
    ["risk", ["risk_management"], ["risk"]],
    ["compliance", ["compliance"], ["compliance"]],
    ["ISMS", ["isms"], ["isms"]],
    ["combined", ["risk_management", "isms"], ["risk", "isms"]],
    ["none", [], []],
]) {
    test(`only authorized dashboard sections load for ${label}`, async () => {
        const { calls } = await mountDashboard({ groups, isms: { available: true, options: [], rows: [] } });
        for (const section of ["risk", "compliance", "isms"]) {
            expect(calls.some((call) => call.method === `get_executive_${section}_dashboard`))
                .toBe(expected.includes(section));
        }
        const titles = queryAll(".o_grc_dashboard h2").map((node) => node.textContent);
        expect(titles).toEqual(expected.map((section) => ({
            risk: "Risk Management", compliance: "Compliance", isms: "ISMS ISO27002 Controls",
        })[section]));
    });
}
