import { describe, expect, it } from "vitest";
import { AJDS_PROVENANCE, contrastRatio, DARK_PALETTE, LIGHT_PALETTE, RADII } from "../src/index";

describe("AJDS Editorial Intelligence Systems design tokens", () => {
  it("matches canonical AJDS Editorial Intelligence hex values", () => {
    expect(AJDS_PROVENANCE.version).toBe("0.1.0");
    expect(DARK_PALETTE.signal).toBe("#E8FF5A");
    expect(DARK_PALETTE.bg).toBe("#080808");
    expect(DARK_PALETTE.surface).toBe("#0F0F0F");
    expect(DARK_PALETTE.data).toBe("#4DACFF");
    expect(DARK_PALETTE.critical).toBe("#FF4545");
    expect(DARK_PALETTE.warning).toBe("#FFB340");
    expect(DARK_PALETTE.success).toBe("#3DFFB0");
    expect(DARK_PALETTE.textPrimary).toBe("#F2F2F2");
  });

  it("satisfies WCAG AA (>= 4.5:1) on Dark canvas and Signal CTA", () => {
    expect(contrastRatio(DARK_PALETTE.textPrimary, DARK_PALETTE.bg)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(DARK_PALETTE.textPrimary, DARK_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(DARK_PALETTE.textSecondary, DARK_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(DARK_PALETTE.signalInk, DARK_PALETTE.signal)).toBeGreaterThanOrEqual(7.0);
    expect(contrastRatio(DARK_PALETTE.data, DARK_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
  });

  it("satisfies WCAG AA (>= 4.5:1) on Editorial Paper light-split and governed radii", () => {
    expect(contrastRatio(LIGHT_PALETTE.textPrimary, LIGHT_PALETTE.bg)).toBeGreaterThanOrEqual(7.0);
    expect(contrastRatio(LIGHT_PALETTE.textSecondary, LIGHT_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
    expect(RADII.control).toBe(4);
    expect(RADII.card).toBe(8);
    expect(RADII.pill).toBe(999);
  });
});
