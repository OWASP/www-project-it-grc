/** @odoo-module **/

import { registry } from "@web/core/registry";
import { BadgeField } from "@web/views/fields/badge/badge_field";
import {
    Many2OneField,
    buildM2OFieldDescription,
} from "@web/views/fields/many2one/many2one_field";

class DataClassificationMany2One extends Many2OneField {
    static template = "grcbit_base.DataClassificationMany2One";
    static components = { ...Many2OneField.components, BadgeField };
}

registry.category("fields").add(
    "data_classification_many2one",
    buildM2OFieldDescription(DataClassificationMany2One),
);
