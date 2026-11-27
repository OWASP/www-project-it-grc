import { expect, test } from "@odoo/hoot";
import { queryAll, queryOne, select } from "@odoo/hoot-dom";
import { animationFrame } from "@odoo/hoot-mock";
import { allowTranslations, mountWithCleanup, patchWithCleanup } from "@web/../tests/web_test_helpers";
import { user } from "@web/core/user";
import { ExecutiveDashboard } from "../src/dashboard";

function allowDashboardGroups(groups) {
    patchWithCleanup(user, { hasGroup: async (group) => groups.includes(group) });
}

test("heat map colors remain visible and compliance gauges reflect their scores", async () => {
    allowTranslations();
    allowDashboardGroups(["grcbit_base.group_risk_management", "grcbit_base.group_compliance", "grcbit_base.group_isms"]);
    const orm = {
        async call(model, method) {
            if (method === "get_executive_isms_dashboard") {
                return { available: false };
            }
            if (model === "risk.factor") {
                return {
                    options: { classifications: [], assessment_types: [], company_risks: [] },
                    levels: [
                        { id: 1, name: "Low" },
                        { id: 2, name: "High" },
                    ],
                    counts: [{ inherent_id: 1, residual_id: 2, count: 3 }],
                    total: 3,
                };
            }
            return {
                options: [],
                rows: [0, 25, 50, 75, 100, null].map((percentage, index) => ({
                    id: index + 1,
                    name: `Version ${index + 1}`,
                    percentage,
                    covered: 0,
                    total: percentage === null ? 0 : 1,
                })),
            };
        },
    };
    await mountWithCleanup(ExecutiveDashboard, {
        env: { services: { orm, notification: { add() {} } } },
        noMainContainer: true,
    });

    expect(".o_grc_heatmap tbody tr").toHaveCount(3);
    const heatmap = queryOne(".o_grc_heatmap");
    const riskTitle = queryOne(".o_grc_dashboard > h2");
    const classificationFilter = queryOne("select[name='classification']");
    const riskExplanation = [...queryAll(".o_grc_dashboard > p")]
        .find((paragraph) => paragraph.textContent.includes("Number of active risk factors"));
    expect(queryAll(".o_grc_dashboard h1")).toHaveCount(0);
    expect(riskTitle.textContent).toBe("Risk Management");
    expect(Boolean(riskTitle.compareDocumentPosition(classificationFilter) & Node.DOCUMENT_POSITION_FOLLOWING))
        .toBe(true);
    expect(Boolean(classificationFilter.compareDocumentPosition(heatmap) & Node.DOCUMENT_POSITION_FOLLOWING))
        .toBe(true);
    expect(Boolean(heatmap.compareDocumentPosition(riskExplanation) & Node.DOCUMENT_POSITION_FOLLOWING))
        .toBe(true);
    const heatCell = queryOne(".o_grc_heatmap tbody tr:first-child td:nth-child(2)");
    expect(heatCell.textContent).toBe("3");
    expect(getComputedStyle(heatCell).backgroundColor).toBe("rgb(224, 102, 102)");
    expect(getComputedStyle(heatCell).boxShadow).toBe("none");
    const unknownCell = queryOne(".o_grc_heatmap tbody tr:last-child td:nth-child(2)");
    expect(getComputedStyle(unknownCell).backgroundColor).toBe("rgb(233, 236, 239)");

    const gauges = queryAll(".o_grc_compliance_gauge[role='progressbar']");
    expect(gauges.length).toBe(5);
    for (const [index, percentage] of [0, 25, 50, 75, 100].entries()) {
        expect(gauges[index].getAttribute("aria-valuenow")).toBe(String(percentage));
        expect(gauges[index].style.getPropertyValue("--o-grc-compliance-color"))
            .toBe(`hsl(${percentage * 1.2}, 68%, 40%)`);
        expect(gauges[index].style.getPropertyValue("--o-grc-compliance-value"))
            .toBe(`${percentage}%`);
        expect(getComputedStyle(gauges[index]).backgroundImage.startsWith("conic-gradient(")).toBe(true);
    }
    expect(getComputedStyle(gauges[0].firstElementChild, "::before").backgroundColor)
        .toBe("rgb(171, 33, 33)");
    expect(getComputedStyle(gauges[4].firstElementChild, "::before").backgroundColor)
        .toBe("rgb(33, 171, 33)");
    expect(".o_grc_compliance_gauge_empty").toHaveCount(1);
    expect(queryOne(".o_grc_compliance_gauge_empty").textContent.trim()).toBe("Not assessed");

    queryOne(".o_grc_dashboard").style.width = "320px";
    const scroll = queryOne(".table-responsive");
    expect(scroll.scrollWidth > scroll.clientWidth).toBe(true);
    scroll.scrollLeft = scroll.scrollWidth;
    expect(scroll.scrollLeft > 0).toBe(true);
    const chart = queryOne(".o_grc_compliance_chart");
    expect(chart.scrollWidth <= chart.clientWidth).toBe(true);

    const complianceSection = queryOne(".o_grc_dashboard section");
    const complianceTitle = queryOne(".o_grc_dashboard section h2");
    const versionFilter = queryOne("select[name='version']");
    const complianceExplanation = [...complianceSection.querySelectorAll("p")]
        .find((paragraph) => paragraph.textContent.includes("Active requirements linked"));
    expect(complianceTitle.textContent).toBe("Compliance");
    expect(Boolean(complianceTitle.compareDocumentPosition(versionFilter) & Node.DOCUMENT_POSITION_FOLLOWING))
        .toBe(true);
    expect(Boolean(versionFilter.compareDocumentPosition(chart) & Node.DOCUMENT_POSITION_FOLLOWING))
        .toBe(true);
    expect(Boolean(chart.compareDocumentPosition(complianceExplanation) & Node.DOCUMENT_POSITION_FOLLOWING))
        .toBe(true);
});

test("the five-level heat map fits in a short desktop viewport before its filters", async () => {
    allowTranslations();
    allowDashboardGroups(["grcbit_base.group_risk_management", "grcbit_base.group_compliance", "grcbit_base.group_isms"]);
    const orm = {
        async call(model, method) {
            if (method === "get_executive_isms_dashboard") {
                return { available: false };
            }
            if (model === "risk.factor") {
                return {
                    options: {
                        classifications: [],
                        assessment_types: [],
                        company_risks: [{ id: 1, name: "A long strategic risk name" }],
                    },
                    levels: Array.from({ length: 5 }, (_, i) => ({ id: i + 1, name: `Level ${i + 1}` })),
                    counts: [],
                    total: 0,
                };
            }
            return { options: [], rows: [] };
        },
    };
    await mountWithCleanup(ExecutiveDashboard, {
        env: { services: { orm, notification: { add() {} } } },
        noMainContainer: true,
    });

    const dashboard = queryOne(".o_grc_dashboard");
    dashboard.style.width = "1366px";
    dashboard.style.height = "539px";
    const table = queryOne(".o_grc_heatmap");
    expect(".o_grc_heatmap tbody tr").toHaveCount(6);
    expect(table.getBoundingClientRect().bottom <= dashboard.getBoundingClientRect().bottom).toBe(true);
    expect(queryOne("select[name='company']").options.length).toBe(2);
});

test("risk heat map does not collapse in an Odoo action with many compliance versions", async () => {
    allowTranslations();
    allowDashboardGroups(["grcbit_base.group_risk_management", "grcbit_base.group_compliance", "grcbit_base.group_isms"]);
    const orm = {
        async call(model, method) {
            if (method === "get_executive_isms_dashboard") {
                return { available: false };
            }
            if (model === "risk.factor") {
                return {
                    options: { classifications: [], assessment_types: [], company_risks: [] },
                    levels: Array.from({ length: 5 }, (_, i) => ({ id: i + 1, name: `Level ${i + 1}` })),
                    counts: [],
                    total: 0,
                };
            }
            return {
                options: [],
                rows: Array.from({ length: 12 }, (_, i) => ({
                    id: i + 1, name: `Version ${i + 1}`, percentage: 50, covered: 1, total: 2,
                })),
            };
        },
    };
    await mountWithCleanup(ExecutiveDashboard, {
        env: { services: { orm, notification: { add() {} } } },
        noMainContainer: true,
    });

    const dashboard = queryOne(".o_grc_dashboard");
    dashboard.style.cssText = "display: flex; flex-direction: column; width: 811px; height: 595px";
    const scroll = queryOne(".table-responsive");
    const table = queryOne(".o_grc_heatmap");
    expect(scroll.getBoundingClientRect().height >= table.getBoundingClientRect().height).toBe(true);
    expect(scroll.getBoundingClientRect().height > 0).toBe(true);
    expect(dashboard.scrollHeight > dashboard.clientHeight).toBe(true);
    dashboard.scrollTop = dashboard.scrollHeight;
    expect(dashboard.scrollTop > 0).toBe(true);
});

test("ISMS section shows four averages per category after its filter", async () => {
    allowTranslations();
    allowDashboardGroups(["grcbit_base.group_risk_management", "grcbit_base.group_compliance", "grcbit_base.group_isms"]);
    const calls = [];
    const orm = {
        async call(model, method, args, kwargs) {
            if (method === "get_executive_isms_dashboard") {
                calls.push(kwargs.category_id);
                const rows = [
                    { id: 1, name: "Category A", total: 2, control_status: 12.5,
                        control_coverage_percentage: 50, iso_control_design: 30, iso_control_effectiveness: 40 },
                    { id: 2, name: "Category B", total: 0, control_status: null,
                        control_coverage_percentage: null, iso_control_design: null, iso_control_effectiveness: null },
                ];
                return {
                    available: true,
                    options: [{ id: 1, name: "Category A" }, { id: 2, name: "Category B" }],
                    rows: kwargs.category_id ? rows.filter((row) => row.id === kwargs.category_id) : rows,
                };
            }
            if (model === "risk.factor") {
                return { options: { classifications: [], assessment_types: [], company_risks: [] }, levels: [], counts: [], total: 0 };
            }
            return { options: [], rows: [] };
        },
    };
    await mountWithCleanup(ExecutiveDashboard, {
        env: { services: { orm, notification: { add() {} } } },
        noMainContainer: true,
    });

    const section = queryOne(".o_grc_isms");
    const title = section.querySelector("h2");
    const filter = section.querySelector("select[name='category']");
    const chart = section.querySelector(".o_grc_compliance_chart");
    const explanation = [...section.querySelectorAll("p")]
        .find((paragraph) => paragraph.textContent.includes("Each gauge averages"));
    expect(title.textContent).toBe("ISMS ISO27002 Controls");
    expect(Boolean(title.compareDocumentPosition(filter) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
    expect(Boolean(filter.compareDocumentPosition(chart) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
    expect(Boolean(chart.compareDocumentPosition(explanation) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
    expect(section.querySelectorAll(".o_grc_isms_category").length).toBe(2);
    expect([...chart.querySelectorAll("[role='progressbar']")].map((node) => node.getAttribute("aria-valuenow")))
        .toEqual(["12.5", "50", "30", "40"]);
    expect(section.querySelectorAll(".o_grc_compliance_gauge_empty").length).toBe(4);
    expect(filter.options.length).toBe(3);
    await select("2", { target: filter });
    await animationFrame();
    expect(calls).toEqual([false, 2]);
    expect(section.querySelectorAll(".o_grc_isms_category").length).toBe(1);
    expect(section.querySelector(".o_grc_isms_category h3").textContent).toBe("Category B");
});

for (const [label, groups, expected] of [
    ["risk", ["risk_management"], ["risk"]],
    ["compliance", ["compliance"], ["compliance"]],
    ["ISMS", ["isms"], ["isms"]],
    ["combined", ["risk_management", "isms"], ["risk", "isms"]],
    ["none", [], []],
]) {
    test(`only authorized dashboard sections load for ${label}`, async () => {
        allowTranslations();
        allowDashboardGroups(groups.map((group) => `grcbit_base.group_${group}`));
        const calls = [];
        const orm = {
            async call(model, method) {
                calls.push(method);
                if (method === "get_executive_risk_dashboard") {
                    return { options: { classifications: [], assessment_types: [], company_risks: [] }, levels: [], counts: [], total: 0 };
                }
                if (method === "get_executive_compliance_dashboard") {
                    return { options: [], rows: [] };
                }
                return { available: true, options: [], rows: [] };
            },
        };
        await mountWithCleanup(ExecutiveDashboard, {
            env: { services: { orm, notification: { add() {} } } },
            noMainContainer: true,
        });
        for (const section of ["risk", "compliance", "isms"]) {
            expect(calls.includes(`get_executive_${section}_dashboard`)).toBe(expected.includes(section));
        }
        const titles = [...queryAll(".o_grc_dashboard h2")].map((node) => node.textContent);
        expect(titles).toEqual(expected.map((section) => ({
            risk: "Risk Management", compliance: "Compliance", isms: "ISMS ISO27002 Controls",
        })[section]));
    });
}
