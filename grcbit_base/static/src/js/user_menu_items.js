/** @odoo-module **/

import { registry } from "@web/core/registry";

function hiddenUserMenuItem() {
    return {
        type: "item",
        id: "hidden",
        description: "",
        hide: true,
        callback: () => {},
        sequence: 0,
    };
}

const userMenu = registry.category("user_menuitems");
for (const itemId of ["support", "shortcuts", "odoo_account"]) {
    userMenu.add(itemId, hiddenUserMenuItem, { force: true });
}
