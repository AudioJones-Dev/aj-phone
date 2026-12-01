export interface ThemePalette {
  bg: string;
  surface: string;
  surfaceElevated: string;
  border: string;
  textPrimary: string;
  textSecondary: string;
  accent: string;
  success: string;
  warning: string;
  error: string;
}

export const DARK_PALETTE: ThemePalette = {
  bg: "#101113",
  surface: "#181A1E",
  surfaceElevated: "#22252A",
  border: "#30343B",
  textPrimary: "#F4F5F7",
  textSecondary: "#A1A6B0",
  accent: "#8B9DFF",
  success: "#36B37E",
  warning: "#D9A441",
  error: "#E06464",
};

export const LIGHT_PALETTE: ThemePalette = {
  bg: "#F6F7F9",
  surface: "#FFFFFF",
  surfaceElevated: "#EEF0F4",
  border: "#D8DCE3",
  textPrimary: "#111318",
  textSecondary: "#525866",
  accent: "#4A60E0",
  success: "#1F8A5B",
  warning: "#B27A16",
  error: "#C93B3B",
};

export const SPACING_BASE_PX = 4;

export const RADII = {
  card: 10,
  control: 7,
  capsule: 14,
  capsuleChip: 10,
  capsuleButton: 6,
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
