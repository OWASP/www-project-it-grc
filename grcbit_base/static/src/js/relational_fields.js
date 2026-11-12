/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { Many2One } from "@web/views/fields/many2one/many2one";
import {
    Many2ManyTagsField,
    many2ManyTagsField,
} from "@web/views/fields/many2many_tags/many2many_tags_field";
import { Many2XAutocomplete } from "@web/views/fields/relational_utils";

Many2XAutocomplete.props = {
    ...Many2XAutocomplete.props,
    selectedRecordId: { type: Number, optional: true },
};

patch(Many2One.prototype, {
    get many2XAutocompleteProps() {
        return {
            ...super.many2XAutocompleteProps,
            selectedRecordId: this.props.value ? this.props.value.id : undefined,
        };
    },
});

patch(Many2XAutocomplete.prototype, {
    buildRecordSuggestion(request, record) {
        const suggestion = super.buildRecordSuggestion(request, record);
        if (this.props.selectedRecordId === record.id) {
            suggestion.cssClass = [suggestion.cssClass, "o_grcbit_selected_record"]
                .filter(Boolean)
                .join(" ");
        }
        return suggestion;
    },
});

export class TagsOpenMany2ManyTagsField extends Many2ManyTagsField {
    setup() {
        super.setup();
        this.action = useService("action");
    }

    getTagProps(record) {
        const props = super.getTagProps(record);
        props.onClick = (ev) => {
            if (!record.resId) {
                return;
            }
            ev.stopPropagation();
            this.action.doAction({
                type: "ir.actions.act_window",
                res_model: this.relation,
                res_id: record.resId,
                views: [[false, "form"]],
                target: "current",
            });
        };
        return props;
    }
}

registry.category("fields").add("many2many_tags_open", {
    ...many2ManyTagsField,
    component: TagsOpenMany2ManyTagsField,
});
