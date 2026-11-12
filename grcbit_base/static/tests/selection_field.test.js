import { expect, getFixture, test } from "@odoo/hoot";
import { queryOne } from "@odoo/hoot-dom";
import { contains, defineModels, fields, models, mountView } from "@web/../tests/web_test_helpers";

class CompanyProductService extends models.Model {
    _name = "company.product.service";
    type_product_service = fields.Selection({
        selection: [["product", "Product"], ["service", "Service"]],
    });
    _records = [{ id: 1, type_product_service: "product" }];
}

class RiskFactorVulnerabilityManagement extends models.Model {
    _name = "risk.factor.vulnerability.management";
    detection_source = fields.Selection({
        selection: [["pentest", "Pentest"], ["scanning", "Scanning"]],
    });
    _records = [{ id: 1, detection_source: "scanning" }];
}

defineModels([CompanyProductService, RiskFactorVulnerabilityManagement]);

function addConflictingDropdownStyle() {
    const style = document.createElement("style");
    style.textContent = ".o_field_selection_menu .dropdown-item { font-weight: normal !important; }";
    getFixture().append(style);
}

function expectSelectedBold(label) {
    const selected = queryOne(".o_field_selection_menu .o_select_menu_item.selected");
    const other = queryOne(".o_field_selection_menu .o_select_menu_item:not(.selected)");
    expect(selected).toHaveText(label);
    expect(Number(getComputedStyle(selected).fontWeight)).toBe(700);
    expect(Number(getComputedStyle(other).fontWeight)).toBeLessThan(700);
}

test.tags("desktop");
test("risk management selection highlights the current value after it changes", async () => {
    addConflictingDropdownStyle();
    await mountView({
        type: "form",
        resModel: "company.product.service",
        resId: 1,
        arch: '<form><field name="type_product_service"/></form>',
    });

    await contains(".o_field_widget[name='type_product_service'] input").click();
    expectSelectedBold("Product");
    await contains(".o_field_selection_menu .o_select_menu_item:eq(1)").click();
    await contains(".o_field_widget[name='type_product_service'] input").click();
    expectSelectedBold("Service");
});

test.tags("mobile");
test("vulnerability selection highlights the current value in the bottom sheet", async () => {
    addConflictingDropdownStyle();
    await mountView({
        type: "form",
        resModel: "risk.factor.vulnerability.management",
        resId: 1,
        arch: '<form><field name="detection_source"/></form>',
    });

    await contains(".o_field_widget[name='detection_source'] input").click();
    expect(".o_bottom_sheet .o_field_selection_menu").toHaveCount(1);
    expectSelectedBold("Scanning");
});
