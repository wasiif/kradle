import { describe, expect, it } from 'vitest';
import { contrastRatio } from '@/lib/theme/contrast';
import { THEME_META, THEME_NAMES, THEMES, isThemeName } from '@/lib/theme/tokens';

it('exports the four themes in order', () => {
  expect(THEME_NAMES).toEqual(['paper', 'sepia', 'charcoal', 'oled']);
  expect(Object.keys(THEME_META)).toEqual(['paper', 'sepia', 'charcoal', 'oled']);
});

it('guards theme names', () => {
  expect(isThemeName('sepia')).toBe(true);
  expect(isThemeName('neon')).toBe(false);
  expect(isThemeName(null)).toBe(false);
});

it('uses the approved corrected hex values', () => {
  expect(THEMES.paper).toMatchObject({ canvas: '#FAFAFA', ink: '#1F2937', muted: '#6B7280', primary: '#475569' });
  expect(THEMES.sepia).toMatchObject({ canvas: '#FBF0D9', ink: '#5F4B32', muted: '#6F5E48', line: '#E6D7B8' });
  expect(THEMES.charcoal).toMatchObject({ canvas: '#18181B', ink: '#E4E4E7', muted: '#A1A1AA', primary: '#64748B' });
  expect(THEMES.oled).toMatchObject({ canvas: '#000000', ink: '#D1D5DB', muted: '#9CA3AF', primary: '#64748B' });
  expect(THEMES.paper).toMatchObject({ accent: '#3B82F6', accentText: '#1D4ED8', colorScheme: 'light' });
  expect(THEMES.oled).toMatchObject({ accent: '#3B82F6', accentText: '#60A5FA', colorScheme: 'dark' });
});

describe.each(THEME_NAMES)('%s theme contrast', (name) => {
  const t = THEMES[name];
  it('meets WCAG AA for body and UI text', () => {
    expect(contrastRatio(t.ink, t.canvas)).toBeGreaterThanOrEqual(7);
    expect(contrastRatio(t.muted, t.canvas)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(t.primaryFg, t.primary)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(t.accentText, t.canvas)).toBeGreaterThanOrEqual(4.5);
  });

  it('meets 3:1 for accent fills and input borders', () => {
    expect(contrastRatio(t.accent, t.canvas)).toBeGreaterThanOrEqual(3);
    expect(contrastRatio(t.inputBorder, t.canvas)).toBeGreaterThanOrEqual(3);
  });

  it('uses accessible hover button contrast', () => {
    expect(contrastRatio(t.primaryFg, t.primaryHover)).toBeGreaterThanOrEqual(4.5);
  });
});
