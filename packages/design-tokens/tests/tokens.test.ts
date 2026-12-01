import { describe, expect, it } from "vitest";
import { contrastRatio, DARK_PALETTE, LIGHT_PALETTE, RADII } from "../src/index";

describe("PHŌNĒ design tokens", () => {
  it("satisfies WCAG AA (>= 4.5:1) for primary and secondary text on Dark theme", () => {
    expect(contrastRatio(DARK_PALETTE.textPrimary, DARK_PALETTE.bg)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(DARK_PALETTE.textPrimary, DARK_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(DARK_PALETTE.textSecondary, DARK_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(DARK_PALETTE.accent, DARK_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
  });

  it("satisfies WCAG AA (>= 4.5:1) for primary and secondary text on Light theme", () => {
    expect(contrastRatio(LIGHT_PALETTE.textPrimary, LIGHT_PALETTE.bg)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(LIGHT_PALETTE.textPrimary, LIGHT_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(LIGHT_PALETTE.textSecondary, LIGHT_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(LIGHT_PALETTE.accent, LIGHT_PALETTE.surface)).toBeGreaterThanOrEqual(4.5);
  });

  it("preserves concentric capsule radii", () => {
    expect(RADII.capsule - 4).toBe(RADII.capsuleChip);
    expect(RADII.capsule - 8).toBe(RADII.capsuleButton);
  });
});
