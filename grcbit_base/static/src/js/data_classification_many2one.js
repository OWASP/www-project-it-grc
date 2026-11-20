/** @odoo-module **/

import { registry } from "@web/core/registry";
import { BadgeField, badgeField } from "@web/views/fields/badge/badge_field";
import {
    Many2OneField,
    buildM2OFieldDescription,
} from "@web/views/fields/many2one/many2one_field";

export class DataClassificationBadge extends BadgeField {
    static template = "grcbit_base.DataClassificationBadge";

    get badgeStyle() {
        const color = this.props.record.data[this.props.colorField] || 0;
        const hue = (color * 137.50776405003785) % 360;
        return `background-color: hsl(${hue}, 65%, 25%); color: white;`;
    }
}

registry.category("fields").add("data_classification_badge", {
    ...badgeField,
    component: DataClassificationBadge,
});

class DataClassificationMany2One extends Many2OneField {
    static template = "grcbit_base.DataClassificationMany2One";
    static components = { ...Many2OneField.components, DataClassificationBadge };
}

registry.category("fields").add(
    "data_classification_many2one",
    buildM2OFieldDescription(DataClassificationMany2One),
);
