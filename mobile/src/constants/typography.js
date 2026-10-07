// Text styles. Colour is applied separately (see AppText) so these stay theme-neutral.

export const typography = {
  display: { fontSize: 26, lineHeight: 32, fontWeight: '700' },
  h1: { fontSize: 22, lineHeight: 28, fontWeight: '700' },
  h2: { fontSize: 18, lineHeight: 24, fontWeight: '700' },
  h3: { fontSize: 16, lineHeight: 22, fontWeight: '600' },
  body: { fontSize: 14, lineHeight: 20, fontWeight: '400' },
  bodyStrong: { fontSize: 14, lineHeight: 20, fontWeight: '600' },
  label: { fontSize: 12, lineHeight: 16, fontWeight: '600', letterSpacing: 0.4 },
  caption: { fontSize: 12, lineHeight: 16, fontWeight: '400' },
  badge: { fontSize: 11, lineHeight: 14, fontWeight: '700', letterSpacing: 0.5 },
};

// Caps accessibility font scaling so layouts stay intact on large-text settings.
export const MAX_FONT_SCALE = 1.3;
