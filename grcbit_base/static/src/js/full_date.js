/** @odoo-module **/

import { localization } from "@web/core/l10n/localization";
import { patch } from "@web/core/utils/patch";
import { DateTimeField } from "@web/views/fields/datetime/datetime_field";
import { formatDate, formatDateTime } from "@web/views/fields/formatters";
import { registry } from "@web/core/registry";

registry.category("formatters").add(
    "date",
    (value, options) => formatDate(value, { ...options, numeric: true }),
    { force: true },
);
registry.category("formatters").add(
    "datetime",
    (value, options) => formatDateTime(value, { ...options, numeric: true }),
    { force: true },
);

patch(DateTimeField.prototype, {
    getFormattedValue(valueIndex, numeric) {
        if (!["date", "datetime"].includes(this.field.type)) {
            return super.getFormattedValue(valueIndex, numeric);
        }
        const format = this.field.type === "date" ? localization.dateFormat : localization.dateTimeFormat;
        if (!/yyyy/.test(format)) {
            const value = this.values[valueIndex];
            return value ? (this.field.type === "date" ? value.toISODate() : value.toISO()) : "";
        }
        return super.getFormattedValue(valueIndex, true);
    },
});
