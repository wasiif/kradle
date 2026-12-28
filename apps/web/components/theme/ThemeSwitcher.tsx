'use client';

import { useTheme } from '@/components/theme/ThemeProvider';
import { THEME_META, THEME_NAMES, THEMES } from '@/lib/theme/tokens';

export default function ThemeSwitcher() {
  const { theme, setTheme } = useTheme();

  return (
    <fieldset className="mt-6">
      <legend className="sr-only">Reading theme</legend>
      <div className="grid gap-3 sm:grid-cols-2">
        {THEME_NAMES.map((name) => (
          <label key={name} className="cursor-pointer">
            <input
              type="radio"
              name="kradle-theme"
              value={name}
              checked={theme === name}
              onChange={() => setTheme(name)}
              className="sr-only peer"
            />
            <span className="flex items-center gap-4 rounded-2xl border border-line bg-surface p-4 transition-colors peer-checked:border-accent peer-checked:ring-2 peer-checked:ring-accent peer-focus-visible:ring-2 peer-focus-visible:ring-accent peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-canvas">
              <span
                aria-hidden="true"
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border-2"
                style={{ backgroundColor: THEMES[name].canvas, borderColor: THEMES[name].line }}
              >
                <span
                  className="h-3 w-3 rounded-full"
                  style={{
                    backgroundColor: theme === name ? THEMES[name].accent : THEMES[name].ink,
                  }}
                />
              </span>
              <span>
                <span className="block font-semibold text-ink">{THEME_META[name].label}</span>
                <span className="block text-sm text-muted">{THEME_META[name].description}</span>
              </span>
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
