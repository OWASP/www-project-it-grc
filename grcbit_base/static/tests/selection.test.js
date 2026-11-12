import { describe, expect, test } from "@odoo/hoot";
import { queryOne } from "@odoo/hoot-dom";
import {
    clickFieldDropdown,
    clickFieldDropdownItem,
    defineModels,
    fields,
    models,
    mountView,
} from "@web/../tests/web_test_helpers";

describe.current.tags("desktop");

class SelectionTarget extends models.Model {
    _name = "selection.target";
    name = fields.Char();
    _records = [
        { id: 1, name: "Duplicate" },
        { id: 2, name: "Duplicate" },
        { id: 3, name: "Other" },
    ];
}

class SelectionOwner extends models.Model {
    _name = "selection.owner";
    target_id = fields.Many2one({ relation: "selection.target" });
    _records = [{ id: 1, target_id: 2 }, { id: 2 }];
}

defineModels([SelectionTarget, SelectionOwner]);

test("many2one dropdown marks only the selected record, even with duplicate names", async () => {
    await mountView({
        type: "form",
        resModel: "selection.owner",
        resId: 1,
        arch: '<form><field name="target_id"/></form>',
    });

    await clickFieldDropdown("target_id");
    expect(".o-autocomplete--dropdown-item.o_grcbit_selected_record").toHaveCount(1);
    expect(".o-autocomplete--dropdown-item:not(.o_m2o_dropdown_option):eq(1)")
        .toHaveClass("o_grcbit_selected_record");
    const selected = queryOne(".o_grcbit_selected_record > .dropdown-item");
    const other = queryOne(".o-autocomplete--dropdown-item:not(.o_grcbit_selected_record) > .dropdown-item");
    expect(Number(getComputedStyle(selected).fontWeight) > Number(getComputedStyle(other).fontWeight))
        .toBe(true);

    await clickFieldDropdownItem("target_id", "Other");
    await clickFieldDropdown("target_id");
    expect(".o-autocomplete--dropdown-item.o_grcbit_selected_record").toHaveCount(1);
    expect(".o-autocomplete--dropdown-item.o_grcbit_selected_record").toHaveText("Other");
});

test("many2one dropdown does not mark a record when the field is empty", async () => {
    await mountView({
        type: "form",
        resModel: "selection.owner",
        resId: 2,
        arch: '<form><field name="target_id"/></form>',
    });

    await clickFieldDropdown("target_id");
    expect(".o-autocomplete--dropdown-item.o_grcbit_selected_record").toHaveCount(0);
});
