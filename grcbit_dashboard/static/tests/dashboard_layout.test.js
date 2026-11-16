import { expect, test } from "@odoo/hoot";
import { queryOne } from "@odoo/hoot-dom";
import { mockService, mountWithCleanup } from "@web/../tests/web_test_helpers";
import { ExecutiveDashboard } from "../src/dashboard";

test("the complete risk heat map remains reachable at narrow and wide widths", async () => {
    mockService("orm", {
        async call(model) {
            if (model === "risk.factor") {
                return {
                    options: { classifications: [], assessment_types: [], company_risks: [] },
                    levels: Array.from({ length: 5 }, (_, i) => ({ id: i + 1, name: `Level ${i + 1}` })),
                    counts: [],
                    total: 0,
                };
            }
            return { options: [], rows: [] };
        },
    });
    await mountWithCleanup(ExecutiveDashboard);

    const dashboard = queryOne(".o_grc_dashboard");
    const scroll = queryOne(".o_grc_heatmap_scroll");
    const lastColumn = queryOne(".o_grc_heatmap thead th:last-child");
    expect(".o_grc_heatmap thead th").toHaveCount(7);
    expect(".o_grc_heatmap tbody tr").toHaveCount(6);
    expect(".o_grc_heatmap tbody td").toHaveCount(36);

    dashboard.style.width = "320px";
    dashboard.style.height = "360px";
    expect(scroll.scrollWidth > scroll.clientWidth).toBe(true);
    scroll.scrollLeft = scroll.scrollWidth;
    expect(scroll.scrollLeft > 0).toBe(true);
    expect(lastColumn.getBoundingClientRect().right <= scroll.getBoundingClientRect().right + 1).toBe(true);
    expect(dashboard.scrollHeight > dashboard.clientHeight).toBe(true);

    dashboard.style.width = "1200px";
    expect(scroll.scrollWidth <= scroll.clientWidth + 1).toBe(true);
});
