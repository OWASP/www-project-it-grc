/** @odoo-module **/

// Same scale as the risk level badges in grcbit_risk_management.
const SEVERITY = ["#198754", "#90ee90", "#ffc107", "#fd7e14", "#dc3545"];
const UNKNOWN = "#adb5bd";
const BANDS = { low: "#dc3545", medium: "#e58a00", high: "#5a9e3e", complete: "#198754" };

const channels = (hex) => [1, 3, 5].map((start) => parseInt(hex.slice(start, start + 2), 16));

function luminance(rgb) {
    const [r, g, b] = rgb.map((value) => {
        const channel = value / 255;
        return channel <= 0.03928 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** Color of a 0-based position in a severity scale of `size` levels; gray when unknown. */
export function severityColor(rank, size) {
    if (rank < 0) {
        return UNKNOWN;
    }
    const last = SEVERITY.length - 1;
    return SEVERITY[size > 1 ? Math.min(last, Math.round((rank * last) / (size - 1))) : last];
}

/**
 * Heat map cell colors: the hue is the severity and its strength the share of the busiest cell.
 * Empty cells keep a faint tint so the severity zones stay readable.
 */
export function heatColors(color, share) {
    const strength = share ? 0.65 + 0.35 * Math.sqrt(share) : 0.14;
    const rgb = channels(color).map((value) => Math.round(255 + (value - 255) * strength));
    // Pick whichever ink has more contrast against the blended background.
    const light = luminance(rgb) + 0.05;
    const text = 1.05 / light > light / (luminance(channels("#212529")) + 0.05) ? "#ffffff" : "#212529";
    return { background: `rgb(${rgb.join(", ")})`, text };
}

/** Color of a compliance band, given its key or a percentage. */
export function complianceBand(value) {
    if (typeof value === "string") {
        return BANDS[value];
    }
    return BANDS[value < 50 ? "low" : value < 75 ? "medium" : value < 100 ? "high" : "complete"];
}
