import { rem } from "@mantine/core";

// Mantine palettes derived from the frozen r4 semantic tokens (prototype/css/app.css).
// Shade 6 is the r4 light-theme token and shade 4 the r4 dark-theme token, so every
// filled, light and outline control resolves to the approved accent, positive,
// warning, critical and information colours instead of Mantine's brighter defaults.
export const R4_PALETTES = {
  // --accent #0b6e62 / --accent-hover #095c52; dark --accent #4cc2b0
  teal: ["#e3f1ee", "#c5e6df", "#9fd8cc", "#78cbbb", "#4cc2b0", "#22988a", "#0b6e62", "#095c52", "#084c44", "#063b35"],
  // --pos #1f7a3d; dark --pos #6fcf8a
  green: ["#e5f3e9", "#c6e6cf", "#a2d6b0", "#8ad39f", "#6fcf8a", "#3f9e5a", "#1f7a3d", "#1a6833", "#15562a", "#104420"],
  // --crit #b3261e; dark --crit #ff8a80
  red: ["#fbe9e7", "#f7cdc8", "#f3aba3", "#ff9b92", "#ff8a80", "#d4473c", "#b3261e", "#9c2019", "#841a14", "#6c140f"],
  // --warn #8a5a00; dark --warn #e5b454. Orange shares the r4 warning family.
  yellow: ["#fbf0d9", "#f5dfae", "#efcb7d", "#e9bd62", "#e5b454", "#b98a2a", "#8a5a00", "#754c00", "#5f3e00", "#4a3000"],
  orange: ["#fbf0d9", "#f5dfae", "#efcb7d", "#e9bd62", "#e5b454", "#b98a2a", "#8a5a00", "#754c00", "#5f3e00", "#4a3000"],
  // --info #2b5c9e; dark --info #8db8f2
  blue: ["#e6eef9", "#c9daf2", "#a9c4ea", "#9bbeee", "#8db8f2", "#5a87c8", "#2b5c9e", "#244e87", "#1e4170", "#173359"],
};

export const sentriFaceTheme = {
  primaryColor: "teal",
  primaryShade: { light: 6, dark: 4 },
  autoContrast: true,
  black: "#1c1c1a",
  colors: R4_PALETTES,
  fontFamily: "var(--sf-font)",
  headings: { fontFamily: "var(--sf-font)", fontWeight: "650" },
  // r4 type scale: 12 caption, 13 callout, 14 body, 15 heading, 20 title (app.css .t-*).
  fontSizes: { xs: rem(12), sm: rem(13), md: rem(14), lg: rem(15), xl: rem(20) },
  lineHeights: { xs: "1.34", sm: "1.39", md: "1.43", lg: "1.34", xl: "1.3" },
  radius: { xs: rem(5), sm: rem(6), md: rem(8), lg: rem(12), xl: rem(16) },
  defaultRadius: "md",
  components: {
    PasswordInput: { defaultProps: { visibilityToggleButtonProps: { tabIndex: 0, "aria-label": "Show or hide password" } } },
  },
};
