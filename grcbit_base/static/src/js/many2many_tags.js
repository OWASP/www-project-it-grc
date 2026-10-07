/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import {
    Many2ManyTagsField,
    many2ManyTagsField,
} from "@web/views/fields/many2many_tags/many2many_tags_field";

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
