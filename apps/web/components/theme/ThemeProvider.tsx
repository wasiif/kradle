'use client';

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { isThemeName, THEMES, type ThemeName } from '@/lib/theme/tokens';
import { THEME_STORAGE_KEY } from '@/lib/theme/theme-script';

type ThemeContextValue = { theme: ThemeName; setTheme: (theme: ThemeName) => void };

const ThemeContext = createContext<ThemeContextValue | null>(null);

function applyTheme(theme: ThemeName) {
  document.documentElement.dataset.theme = theme;
  document.querySelectorAll<HTMLMetaElement>('meta[name="theme-color"]').forEach((meta) => {
    meta.content = THEMES[theme].canvas;
  });
}

export default function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<ThemeName>('paper');

  const setTheme = useCallback((next: ThemeName) => {
    if (!isThemeName(next)) return;
    applyTheme(next);
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, next);
    } catch {
      // Storage can be blocked (private mode / quota); theming still works for this page view.
    }
    setThemeState(next);
  }, []);

  useEffect(() => {
    const current = document.documentElement.dataset.theme;
    if (isThemeName(current)) {
      setThemeState(current);
      return;
    }
    const fallback = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'charcoal' : 'paper';
    applyTheme(fallback);
    setThemeState(fallback);
  }, []);

  const value = useMemo(() => ({ theme, setTheme }), [theme, setTheme]);
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme(): ThemeContextValue {
  const value = useContext(ThemeContext);
  if (!value) throw new Error('useTheme must be used within ThemeProvider');
  return value;
}
