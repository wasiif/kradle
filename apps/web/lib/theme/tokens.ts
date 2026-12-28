export const THEME_NAMES = ['paper', 'sepia', 'charcoal', 'oled'] as const;
export type ThemeName = (typeof THEME_NAMES)[number];

export type ThemeTokens = {
  canvas: string;
  surface: string;
  ink: string;
  muted: string;
  line: string;
  inputBorder: string;
  primary: string;
  primaryFg: string;
  primaryHover: string;
  accent: string;
  accentText: string;
  colorScheme: 'light' | 'dark';
};

export const THEMES: Record<ThemeName, ThemeTokens> = {
  paper: {
    canvas: '#FAFAFA',
    surface: '#FFFFFF',
    ink: '#1F2937',
    muted: '#6B7280',
    line: '#E5E7EB',
    inputBorder: '#6B7280',
    primary: '#475569',
    primaryFg: '#FFFFFF',
    primaryHover: '#334155',
    accent: '#3B82F6',
    accentText: '#1D4ED8',
    colorScheme: 'light',
  },
  sepia: {
    canvas: '#FBF0D9',
    surface: '#FFF8E8',
    ink: '#5F4B32',
    muted: '#6F5E48',
    line: '#E6D7B8',
    inputBorder: '#6F5E48',
    primary: '#475569',
    primaryFg: '#FFFFFF',
    primaryHover: '#334155',
    accent: '#3B82F6',
    accentText: '#1D4ED8',
    colorScheme: 'light',
  },
  charcoal: {
    canvas: '#18181B',
    surface: '#202024',
    ink: '#E4E4E7',
    muted: '#A1A1AA',
    line: '#27272A',
    inputBorder: '#71717A',
    primary: '#64748B',
    primaryFg: '#FFFFFF',
    primaryHover: '#596A80',
    accent: '#3B82F6',
    accentText: '#60A5FA',
    colorScheme: 'dark',
  },
  oled: {
    canvas: '#000000',
    surface: '#0A0A0B',
    ink: '#D1D5DB',
    muted: '#9CA3AF',
    line: '#27272A',
    inputBorder: '#71717A',
    primary: '#64748B',
    primaryFg: '#FFFFFF',
    primaryHover: '#596A80',
    accent: '#3B82F6',
    accentText: '#60A5FA',
    colorScheme: 'dark',
  },
};

export const THEME_META: Record<ThemeName, { label: string; description: string }> = {
  paper: { label: 'Paper', description: 'Clean light mode' },
  sepia: { label: 'Sepia', description: 'Warm eye-care' },
  charcoal: { label: 'Charcoal', description: 'Soft dark mode' },
  oled: { label: 'OLED', description: 'True black night mode' },
};

export function isThemeName(value: unknown): value is ThemeName {
  return typeof value === 'string' && (THEME_NAMES as readonly string[]).includes(value);
}
