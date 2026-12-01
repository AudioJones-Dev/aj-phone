/**
 * Canonical AJ Digital Design System (AJDS 0.1.0 — Editorial Intelligence Systems)
 * Provenance:
 * - AudioJones-Dev/audiojones.com/docs/design/DESIGN.md (blob 3c1e7e09f85665b28808b4c70ce0ee33d15ebaea)
 * - AudioJones-Dev/aj-digital-dashboard-system/tokens/ajds.tokens.json (v0.1.0)
 *
 * PHŌNĒ consumes AJDS tokens directly rather than inventing an independent design system.
 */

export const AJDS_PROVENANCE = {
  version: "0.1.0",
  designLanguage: "Editorial Intelligence Systems",
  designBlob: "3c1e7e09f85665b28808b4c70ce0ee33d15ebaea",
  designSource: "AudioJones-Dev/audiojones.com/docs/design/DESIGN.md",
  sharedRepo: "AudioJones-Dev/aj-digital-dashboard-system",
  runeRev: "73a372dd63b81b3a5f06264f066bd3d06ba4afd7",
} as const;

export interface ThemePalette {
  bg: string;
  surface: string;
  surfaceElevated: string;
  selected: string;
  border: string;
  borderStrong: string;
  textPrimary: string;
  textSecondary: string;
  signal: string;
  signalInk: string;
  data: string;
  success: string;
  warning: string;
  critical: string;
  /** Back-compat aliases mapped to AJDS semantic roles */
  accent: string;
  error: string;
}

export const DARK_PALETTE: ThemePalette = {
  bg: "#080808",
  surface: "#0F0F0F",
  surfaceElevated: "#161616",
  selected: "#1E1E1E",
  border: "#222222",
  borderStrong: "#333333",
  textPrimary: "#F2F2F2",
  textSecondary: "#A8A8A8",
  signal: "#E8FF5A",
  signalInk: "#080808",
  data: "#4DACFF",
  success: "#3DFFB0",
  warning: "#FFB340",
  critical: "#FF4545",
  accent: "#E8FF5A",
  error: "#FF4545",
};

export const LIGHT_PALETTE: ThemePalette = {
  bg: "#F4F1E9",
  surface: "#F2F2F2",
  surfaceElevated: "#FFFFFF",
  selected: "#D8D3C6",
  border: "#D8D3C6",
  borderStrong: "#6E6E6E",
  textPrimary: "#080808",
  textSecondary: "#525252",
  signal: "#E8FF5A",
  signalInk: "#080808",
  data: "#080808",
  success: "#13795B",
  warning: "#9A5B00",
  critical: "#C92A2A",
  accent: "#080808",
  error: "#C92A2A",
};

export const TYPOGRAPHY = {
  display: 'Syne, "DM Sans", ui-sans-serif, system-ui, sans-serif',
  body: '"DM Sans", ui-sans-serif, system-ui, -apple-system, sans-serif',
  mono: '"DM Mono", ui-monospace, "SFMono-Regular", Consolas, monospace',
} as const;

export const SPACING_BASE_PX = 4;

/** Governed AJDS radii (sharper): controls 4px, cards 8px, pill 999px. */
export const RADII = {
  none: 0,
  control: 4,
  card: 8,
  capsule: 8,
  capsuleChip: 4,
  capsuleButton: 4,
  pill: 999,
} as const;

function srgbChannelToLinear(hexByte: number): number {
  const s = hexByte / 255;
  return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
}

export function relativeLuminance(hex: string): number {
  const clean = hex.replace("#", "");
  const r = parseInt(clean.slice(0, 2), 16);
  const g = parseInt(clean.slice(2, 4), 16);
  const b = parseInt(clean.slice(4, 6), 16);
  return (
    0.2126 * srgbChannelToLinear(r) +
    0.7152 * srgbChannelToLinear(g) +
    0.0722 * srgbChannelToLinear(b)
  );
}

export function contrastRatio(fgHex: string, bgHex: string): number {
  const l1 = relativeLuminance(fgHex);
  const l2 = relativeLuminance(bgHex);
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}
