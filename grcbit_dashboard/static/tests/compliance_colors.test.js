import { expect, test } from "@odoo/hoot";
import { complianceColor } from "../src/compliance_colors";

test("compliance colors progress from red through amber to green", () => {
    expect(complianceColor(0)).toBe("hsl(0, 68%, 40%)");
    expect(complianceColor(25)).toBe("hsl(30, 68%, 40%)");
    expect(complianceColor(50)).toBe("hsl(60, 68%, 40%)");
    expect(complianceColor(75)).toBe("hsl(90, 68%, 40%)");
    expect(complianceColor(100)).toBe("hsl(120, 68%, 40%)");
});
