/** @odoo-module **/

export function complianceColor(percentage) {
    return `hsl(${Math.round(percentage * 1.2)}, 68%, 40%)`;
}
