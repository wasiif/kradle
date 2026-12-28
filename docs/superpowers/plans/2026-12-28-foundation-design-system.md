# Kradle Foundation & Design System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace Kradle's ad-hoc cream/terracotta styling with the approved four-theme, AA-contrast design system (tokens, CSS variables, fonts, no-flash theme switching, accessible theme picker) and migrate existing pages onto it.

**Architecture:** One source of truth for palette values in `lib/theme/tokens.ts`, mirrored as CSS custom properties in `app/globals.css` and exposed to Tailwind as semantic color names. A tiny inline boot script sets `data-theme` on `<html>` before paint; a client `ThemeProvider` owns runtime switching and `localStorage` persistence. Fonts are loaded with `next/font/google` and exposed as CSS variables. No backend or Supabase work in this plan.

**Tech Stack:** Next.js 14.2.15 (App Router), React 18.3.1, TypeScript 5.5 (strict), Tailwind CSS 3.4, Vitest + @testing-library/react + jest-dom + user-event (new dev dependencies).

**Spec:** `docs/superpowers/specs/2026-12-28-kradle-design.md` (§4 Design system, §7.5 Theme implementation, §11 Milestone 0). This plan covers Milestone 0 only; Milestones 1–4 get their own plans.

---

## Global Constraints

- Work in `apps/web`; package manager is **npm** (keep `package-lock.json`). All commands below run from `apps/web` unless stated.
- Versions stay on Next **14.2.15**, React **18.3.1**, Tailwind **3.4.x**, TypeScript strict. Do not upgrade Next/React for this work.
- No new runtime dependencies. Only dev dependencies: `vitest`, `@vitejs/plugin-react`, `jsdom`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`.
- Exact palette (uppercase hex in both TS and CSS):

| token | paper | sepia | charcoal | oled |
|---|---|---|---|---|
| `canvas` | `#FAFAFA` | `#FBF0D9` | `#18181B` | `#000000` |
| `surface` | `#FFFFFF` | `#FFF8E8` | `#202024` | `#0A0A0B` |
| `ink` | `#1F2937` | `#5F4B32` | `#E4E4E7` | `#D1D5DB` |
| `muted` | `#6B7280` | `#6F5E48` | `#A1A1AA` | `#9CA3AF` |
| `line` | `#E5E7EB` | `#E6D7B8` | `#27272A` | `#27272A` |
| `inputBorder` | `#6B7280` | `#6F5E48` | `#71717A` | `#71717A` |
| `primary` | `#475569` | `#475569` | `#64748B` | `#64748B` |
| `primaryFg` | `#FFFFFF` | `#FFFFFF` | `#FFFFFF` | `#FFFFFF` |
| `primaryHover` | `#334155` | `#334155` | `#596A80` | `#596A80` |
| `accent` | `#3B82F6` | `#3B82F6` | `#3B82F6` | `#3B82F6` |
| `accentText` | `#1D4ED8` | `#1D4ED8` | `#60A5FA` | `#60A5FA` |
| `colorScheme` | `light` | `light` | `dark` | `dark` |

- Contrast floors (WCAG AA): `ink`/`canvas` ≥ 7; `muted`, `accentText`, `primaryFg`/`primary` on `canvas` ≥ 4.5; `accent` and `inputBorder` on `canvas` ≥ 3.
- `#3B82F6` (`accent`) is never used for text on light themes — `accentText` is the text color.
- Tailwind class names come only from the semantic map: `canvas, surface, ink, muted, line, input, primary, primary-fg, primary-hover, accent, accent-text` (e.g. `bg-canvas`, `bg-surface`, `text-ink`, `text-muted`, `border-line`, `border-input`, `bg-primary`, `text-primary-fg`, `hover:bg-primary-hover`, `bg-accent`, `ring-accent`, `text-accent-text`). Token colors do not support `/NN` opacity modifiers — don't use them.
- Theme storage key is exactly `kradle-theme`; valid values are exactly `paper | sepia | charcoal | oled`; default with no preference is `charcoal` when `(prefers-color-scheme: dark)` matches, otherwise `paper`.
- Font CSS variables: `--font-inter`, `--font-literata`, `--font-merriweather`, `--font-atkinson`, `--font-nunito`, `--font-nastaliq`, `--font-lateef`. Inter is the only preloaded font.
- No Appwrite, no Supabase, no API changes in Milestone 0. Do not touch `components/reader/ReaderControls.tsx` or `components/reader` / `app/reader/[id]`'s `--reader-*` styles; the reader is rebuilt in Milestone 3.
- Use conventional commits per task: `feat(theme): …`, `test(theme): …`, `chore(web): …`.

## Review Focus

- **Invalid or inaccessible `localStorage`** (`'neon'`, empty string, `getItem` throws in private/blocked storage) → first paint must still get a valid theme (`paper`) and never throw. Covered by boot-script tests in Task 4.
- **First visit with OS dark preference and no stored theme** → `<html data-theme>` is `charcoal` before paint. Covered by the boot-script test in Task 4.
- **Stored theme after a hard reload** → the theme is applied from `localStorage` before paint with no Paper flash; verified by the boot-script test (stored `sepia`) and the manual reload check in Task 8.
- **Token drift between `tokens.ts` and `globals.css`** → a changed hex only in one place fails the sync test. Covered in Task 3.
- **Legacy or hardcoded colors left on existing pages** (`var(--accent)`, `bg-white`, `stone-*`, terracotta hex/shadows) → fail-content or low-contrast panels in dark themes. Covered by the banned-pattern scan in Task 7.
- **Keyboard-only theme selection** → native radios in the picker are focusable and operable with clicks/keys and update `data-theme` immediately. Covered by the switcher test in Task 6.

---

### Task 1: Test tooling (Vitest + Testing Library)

**Files:**
- Modify: `apps/web/package.json`
- Create: `apps/web/vitest.config.ts`
- Create: `apps/web/tests/setup.ts`
- Create: `apps/web/tests/smoke.test.tsx`

**Interfaces:**
- Consumes: nothing
- Produces: `npm test` (single run) and `npm run test:watch`; test files matched by `tests/**/*.test.{ts,tsx}`; alias `@/` → `apps/web/`; `toBeInTheDocument()` matchers available.

- [ ] **Step 1: Install dev dependencies and add scripts**

From `apps/web`:

```bash
npm install -D vitest @vitejs/plugin-react jsdom @testing-library/react @testing-library/jest-dom @testing-library/user-event
```

In `apps/web/package.json`, add to `"scripts"`:

```json
"test": "vitest run",
"test:watch": "vitest"
```

- [ ] **Step 2: Create `apps/web/vitest.config.ts`**

```ts
import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [react()],
  esbuild: { jsx: 'automatic' },
  test: {
    environment: 'jsdom',
    setupFiles: ['./tests/setup.ts'],
    include: ['tests/**/*.test.{ts,tsx}'],
    restoreMocks: true,
  },
  resolve: {
    alias: { '@': fileURLToPath(new URL('.', import.meta.url)) },
  },
});
```

- [ ] **Step 3: Create `apps/web/tests/setup.ts`**

```ts
import '@testing-library/jest-dom/vitest';
```

- [ ] **Step 4: Create `apps/web/tests/smoke.test.tsx`**

```tsx
import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';

it('renders with jest-dom matchers', () => {
  render(<p>Kradle</p>);
  expect(screen.getByText('Kradle')).toBeInTheDocument();
});
```

- [ ] **Step 5: Run tests**

Run: `npm test`
Expected: 1 test file passed, 1 test passed. (Run it once before creating the smoke test if you want to see the tooling fail; after Step 4 it must pass.)

- [ ] **Step 6: Commit**

```bash
git add apps/web/package.json apps/web/package-lock.json apps/web/vitest.config.ts apps/web/tests/setup.ts apps/web/tests/smoke.test.tsx
git commit -m "chore(web): add vitest and testing library setup"
```

---

### Task 2: Theme tokens and contrast utility

**Files:**
- Create: `apps/web/lib/theme/tokens.ts`
- Create: `apps/web/lib/theme/contrast.ts`
- Create: `apps/web/tests/theme/contrast.test.ts`
- Create: `apps/web/tests/theme/tokens.test.ts`

**Interfaces:**
- Produces (exact exports):
  - `tokens.ts`: `THEME_NAMES: readonly ['paper','sepia','charcoal','oled']`, `ThemeName`, `ThemeTokens`, `THEMES: Record<ThemeName, ThemeTokens>`, `THEME_META: Record<ThemeName, { label: string; description: string }>`, `isThemeName(value: unknown): value is ThemeName`.
  - `contrast.ts`: `relativeLuminance(hex: string): number`, `contrastRatio(foreground: string, background: string): number`.

- [ ] **Step 1: Write failing tests for contrast**

`apps/web/tests/theme/contrast.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import { contrastRatio, relativeLuminance } from '@/lib/theme/contrast';

describe('relativeLuminance', () => {
  it('is 0 for black and 1 for white', () => {
    expect(relativeLuminance('#000000')).toBe(0);
    expect(relativeLuminance('#FFFFFF')).toBe(1);
  });

  it('rejects malformed colors', () => {
    expect(() => relativeLuminance('#fff')).toThrow('Invalid hex color');
    expect(() => relativeLuminance('red')).toThrow('Invalid hex color');
  });
});

describe('contrastRatio', () => {
  it('is 21 for black on white', () => {
    expect(contrastRatio('#000000', '#FFFFFF')).toBeCloseTo(21, 1);
  });

  it('is order-independent', () => {
    expect(contrastRatio('#1F2937', '#FAFAFA')).toBeCloseTo(contrastRatio('#FAFAFA', '#1F2937'), 5);
  });
});
```

- [ ] **Step 2: Write failing tests for tokens and contrast floors**

`apps/web/tests/theme/tokens.test.ts`:

```ts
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
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `npm test -- tests/theme`
Expected: FAIL — cannot resolve `@/lib/theme/contrast` / `@/lib/theme/tokens`.

- [ ] **Step 4: Implement `apps/web/lib/theme/contrast.ts`**

```ts
const HEX_PATTERN = /^#[0-9a-fA-F]{6}$/;

function channelToLinear(value: number): number {
  const srgb = value / 255;
  return srgb <= 0.03928 ? srgb / 12.92 : Math.pow((srgb + 0.055) / 1.055, 2.4);
}

export function relativeLuminance(hex: string): number {
  if (!HEX_PATTERN.test(hex)) throw new Error(`Invalid hex color: ${hex}`);
  const [r, g, b] = [1, 3, 5].map((i) => channelToLinear(parseInt(hex.slice(i, i + 2), 16)));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrastRatio(foreground: string, background: string): number {
  const a = relativeLuminance(foreground);
  const b = relativeLuminance(background);
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}
```

- [ ] **Step 5: Implement `apps/web/lib/theme/tokens.ts`**

Use the exact table from Global Constraints:

```ts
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
  paper: { canvas: '#FAFAFA', surface: '#FFFFFF', ink: '#1F2937', muted: '#6B7280', line: '#E5E7EB', inputBorder: '#6B7280', primary: '#475569', primaryFg: '#FFFFFF', primaryHover: '#334155', accent: '#3B82F6', accentText: '#1D4ED8', colorScheme: 'light' },
  sepia: { canvas: '#FBF0D9', surface: '#FFF8E8', ink: '#5F4B32', muted: '#6F5E48', line: '#E6D7B8', inputBorder: '#6F5E48', primary: '#475569', primaryFg: '#FFFFFF', primaryHover: '#334155', accent: '#3B82F6', accentText: '#1D4ED8', colorScheme: 'light' },
  charcoal: { canvas: '#18181B', surface: '#202024', ink: '#E4E4E7', muted: '#A1A1AA', line: '#27272A', inputBorder: '#71717A', primary: '#64748B', primaryFg: '#FFFFFF', primaryHover: '#596A80', accent: '#3B82F6', accentText: '#60A5FA', colorScheme: 'dark' },
  oled: { canvas: '#000000', surface: '#0A0A0B', ink: '#D1D5DB', muted: '#9CA3AF', line: '#27272A', inputBorder: '#71717A', primary: '#64748B', primaryFg: '#FFFFFF', primaryHover: '#596A80', accent: '#3B82F6', accentText: '#60A5FA', colorScheme: 'dark' },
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
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `npm test -- tests/theme`
Expected: PASS (3 contrast tests + 3 token tests + 12 per-theme contrast tests, all green).

- [ ] **Step 7: Commit**

```bash
git add apps/web/lib/theme/tokens.ts apps/web/lib/theme/contrast.ts apps/web/tests/theme/contrast.test.ts apps/web/tests/theme/tokens.test.ts
git commit -m "feat(theme): add four-theme tokens with WCAG contrast tests"
```

---

### Task 3: CSS theme variables + Tailwind semantic colors

**Files:**
- Modify: `apps/web/app/globals.css` (full replacement)
- Modify: `apps/web/tailwind.config.ts` (full replacement)
- Create: `apps/web/tests/theme/css-sync.test.ts`

**Interfaces:**
- Consumes: `THEMES`, `THEME_NAMES` from `@/lib/theme/tokens`
- Produces: CSS variables `--color-canvas`, `--color-surface`, `--color-ink`, `--color-muted`, `--color-line`, `--color-input-border`, `--color-primary`, `--color-primary-fg`, `--color-primary-hover`, `--color-accent`, `--color-accent-text` under each `[data-theme='<name>']` selector; Tailwind colors listed in Global Constraints; `font-sans` = Inter stack, `font-serif` = Literata stack. Legacy `:root` variables (`--background`, `--foreground`, `--muted`, `--line`, `--accent`, `--accent-deep`) are removed.

- [ ] **Step 1: Write the failing sync test**

`apps/web/tests/theme/css-sync.test.ts`:

```ts
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { THEMES, THEME_NAMES } from '@/lib/theme/tokens';

const css = readFileSync(path.join(process.cwd(), 'app/globals.css'), 'utf8');

function cssVarName(token: string): string {
  return `--color-${token.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`)}`;
}

describe.each(THEME_NAMES)('globals.css %s block', (theme) => {
  it('matches tokens.ts and color-scheme', () => {
    const block = css.match(new RegExp(`\\[data-theme='${theme}'\\]\\s*\\{([^}]*)\\}`));
    expect(block, `missing [data-theme='${theme}'] block`).not.toBeNull();
    const body = block![1];
    for (const [token, value] of Object.entries(THEMES[theme])) {
      if (token === 'colorScheme') continue;
      expect(body).toContain(`${cssVarName(token)}: ${value};`);
    }
    expect(body).toContain(`color-scheme: ${THEMES[theme].colorScheme};`);
  });
});

it('does not keep legacy global variables', () => {
  for (const legacy of ['--background:', '--foreground:', '--line:', '--accent:', '--accent-deep:']) {
    expect(css).not.toContain(legacy);
  }
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm test -- tests/theme/css-sync.test.ts`
Expected: FAIL — missing `[data-theme='paper']` block.

- [ ] **Step 3: Replace `apps/web/app/globals.css`**

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

[data-theme='paper'] {
  color-scheme: light;
  --color-canvas: #FAFAFA;
  --color-surface: #FFFFFF;
  --color-ink: #1F2937;
  --color-muted: #6B7280;
  --color-line: #E5E7EB;
  --color-input-border: #6B7280;
  --color-primary: #475569;
  --color-primary-fg: #FFFFFF;
  --color-primary-hover: #334155;
  --color-accent: #3B82F6;
  --color-accent-text: #1D4ED8;
}

[data-theme='sepia'] {
  color-scheme: light;
  --color-canvas: #FBF0D9;
  --color-surface: #FFF8E8;
  --color-ink: #5F4B32;
  --color-muted: #6F5E48;
  --color-line: #E6D7B8;
  --color-input-border: #6F5E48;
  --color-primary: #475569;
  --color-primary-fg: #FFFFFF;
  --color-primary-hover: #334155;
  --color-accent: #3B82F6;
  --color-accent-text: #1D4ED8;
}

[data-theme='charcoal'] {
  color-scheme: dark;
  --color-canvas: #18181B;
  --color-surface: #202024;
  --color-ink: #E4E4E7;
  --color-muted: #A1A1AA;
  --color-line: #27272A;
  --color-input-border: #71717A;
  --color-primary: #64748B;
  --color-primary-fg: #FFFFFF;
  --color-primary-hover: #596A80;
  --color-accent: #3B82F6;
  --color-accent-text: #60A5FA;
}

[data-theme='oled'] {
  color-scheme: dark;
  --color-canvas: #000000;
  --color-surface: #0A0A0B;
  --color-ink: #D1D5DB;
  --color-muted: #9CA3AF;
  --color-line: #27272A;
  --color-input-border: #71717A;
  --color-primary: #64748B;
  --color-primary-fg: #FFFFFF;
  --color-primary-hover: #596A80;
  --color-accent: #3B82F6;
  --color-accent-text: #60A5FA;
}

@layer base {
  html {
    background-color: var(--color-canvas);
  }

  body {
    @apply bg-canvas font-sans text-ink antialiased;
    min-height: 100vh;
  }

  a {
    color: inherit;
    text-decoration: none;
  }

  ::selection {
    background-color: color-mix(in srgb, var(--color-accent) 25%, transparent);
  }
}
```

- [ ] **Step 4: Replace `apps/web/tailwind.config.ts`**

```ts
import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./app/**/*.{ts,tsx}', './components/**/*.{ts,tsx}', './lib/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        canvas: 'var(--color-canvas)',
        surface: 'var(--color-surface)',
        ink: 'var(--color-ink)',
        muted: 'var(--color-muted)',
        line: 'var(--color-line)',
        input: 'var(--color-input-border)',
        primary: {
          DEFAULT: 'var(--color-primary)',
          fg: 'var(--color-primary-fg)',
          hover: 'var(--color-primary-hover)',
        },
        accent: {
          DEFAULT: 'var(--color-accent)',
          text: 'var(--color-accent-text)',
        },
      },
      fontFamily: {
        sans: ['var(--font-inter)', 'system-ui', 'Segoe UI', 'sans-serif'],
        serif: ['var(--font-literata)', 'Georgia', 'serif'],
      },
    },
  },
  plugins: [],
};

export default config;
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `npm test -- tests/theme/css-sync.test.ts`
Expected: PASS (4 theme blocks + legacy-variable check).

- [ ] **Step 6: Commit**

```bash
git add apps/web/app/globals.css apps/web/tailwind.config.ts apps/web/tests/theme/css-sync.test.ts
git commit -m "feat(theme): add CSS theme variables and semantic tailwind colors"
```

(The app will look unstyled/wrong until Task 7 migrates pages — that's expected; do not ship a build from here.)

---

### Task 4: Theme boot script + ThemeProvider

**Files:**
- Create: `apps/web/lib/theme/theme-script.ts`
- Create: `apps/web/components/theme/ThemeScript.tsx`
- Create: `apps/web/components/theme/ThemeProvider.tsx`
- Create: `apps/web/tests/theme/theme-boot.test.ts`
- Create: `apps/web/tests/theme/theme-provider.test.tsx`

**Interfaces:**
- Consumes: `isThemeName`, `ThemeName`, `THEMES` from `@/lib/theme/tokens`
- Produces:
  - `theme-script.ts`: `THEME_STORAGE_KEY = 'kradle-theme'`, `THEME_BOOT_SCRIPT: string` (IIFE).
  - `ThemeScript.tsx`: default export server component rendering `<script dangerouslySetInnerHTML={{ __html: THEME_BOOT_SCRIPT }} />`.
  - `ThemeProvider.tsx`: `'use client'`; default export `ThemeProvider({ children })`; named exports `useTheme(): { theme: ThemeName; setTheme: (theme: ThemeName) => void }` (throws `Error('useTheme must be used within ThemeProvider')` outside provider).

- [ ] **Step 1: Write failing boot-script tests**

`apps/web/tests/theme/theme-boot.test.ts`:

```ts
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { THEME_BOOT_SCRIPT, THEME_STORAGE_KEY } from '@/lib/theme/theme-script';

function mockPrefersDark(matches: boolean) {
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: vi.fn().mockImplementation((query: string) => ({
      matches: matches && query === '(prefers-color-scheme: dark)',
      media: query,
      onchange: null,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      addListener: vi.fn(),
      removeListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })),
  });
}

function runBootScript() {
  document.documentElement.removeAttribute('data-theme');
  new Function(THEME_BOOT_SCRIPT)();
  return document.documentElement.dataset.theme;
}

describe('THEME_BOOT_SCRIPT', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mockPrefersDark(false);
  });

  it('uses the stored theme', () => {
    window.localStorage.setItem(THEME_STORAGE_KEY, 'sepia');
    expect(runBootScript()).toBe('sepia');
  });

  it('falls back to paper for an invalid stored value', () => {
    window.localStorage.setItem(THEME_STORAGE_KEY, 'neon');
    expect(runBootScript()).toBe('paper');
  });

  it('uses charcoal on a first visit with OS dark preference', () => {
    mockPrefersDark(true);
    expect(runBootScript()).toBe('charcoal');
  });

  it('falls back to paper when localStorage throws', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    expect(runBootScript()).toBe('paper');
  });
});
```

- [ ] **Step 2: Write failing provider tests**

`apps/web/tests/theme/theme-provider.test.tsx`:

```tsx
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import ThemeProvider, { useTheme } from '@/components/theme/ThemeProvider';
import { THEME_STORAGE_KEY } from '@/lib/theme/theme-script';

function Probe() {
  const { theme, setTheme } = useTheme();
  return (
    <div>
      <span data-testid="current-theme">{theme}</span>
      <button type="button" onClick={() => setTheme('sepia')}>Pick sepia</button>
    </div>
  );
}

describe('ThemeProvider', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.dataset.theme = 'paper';
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('hydrates from the data-theme attribute set by the boot script', async () => {
    document.documentElement.dataset.theme = 'charcoal';
    render(<ThemeProvider><Probe /></ThemeProvider>);
    await waitFor(() => expect(screen.getByTestId('current-theme')).toHaveTextContent('charcoal'));
  });

  it('updates html data-theme, state, and localStorage on setTheme', async () => {
    render(<ThemeProvider><Probe /></ThemeProvider>);
    fireEvent.click(screen.getByRole('button', { name: 'Pick sepia' }));
    expect(document.documentElement.dataset.theme).toBe('sepia');
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('sepia');
    expect(screen.getByTestId('current-theme')).toHaveTextContent('sepia');
  });

  it('still applies a theme when localStorage throws on write', async () => {
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('quota');
    });
    render(<ThemeProvider><Probe /></ThemeProvider>);
    fireEvent.click(screen.getByRole('button', { name: 'Pick sepia' }));
    expect(document.documentElement.dataset.theme).toBe('sepia');
    expect(screen.getByTestId('current-theme')).toHaveTextContent('sepia');
  });

  it('throws when useTheme is used outside a provider', () => {
    const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
    expect(() => render(<Probe />)).toThrow('useTheme must be used within ThemeProvider');
    consoleError.mockRestore();
  });
});
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `npm test -- tests/theme/theme-boot.test.ts tests/theme/theme-provider.test.tsx`
Expected: FAIL — modules not found.

- [ ] **Step 4: Implement `apps/web/lib/theme/theme-script.ts`**

The IIFE must: read `localStorage['kradle-theme']`; accept only the four valid names; otherwise use `matchMedia('(prefers-color-scheme: dark)').matches ? 'charcoal' : 'paper'`; on any exception use `'paper'`; call `document.documentElement.setAttribute('data-theme', resolved)`.

```ts
export const THEME_STORAGE_KEY = 'kradle-theme';

export const THEME_BOOT_SCRIPT = `(function(){try{var k=${JSON.stringify(THEME_STORAGE_KEY)};var s=window.localStorage.getItem(k);var ok=['paper','sepia','charcoal','oled'];var t=ok.indexOf(s)!==-1?s:(window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'charcoal':'paper');document.documentElement.setAttribute('data-theme',t);}catch(e){document.documentElement.setAttribute('data-theme','paper');}})();`;
```

- [ ] **Step 5: Implement `apps/web/components/theme/ThemeScript.tsx`**

```tsx
import { THEME_BOOT_SCRIPT } from '@/lib/theme/theme-script';

export default function ThemeScript() {
  return <script dangerouslySetInnerHTML={{ __html: THEME_BOOT_SCRIPT }} />;
}
```

- [ ] **Step 6: Implement `apps/web/components/theme/ThemeProvider.tsx`**

```tsx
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
```

- [ ] **Step 7: Run tests to verify they pass**

Run: `npm test -- tests/theme/theme-boot.test.ts tests/theme/theme-provider.test.tsx`
Expected: PASS (4 boot tests + 4 provider tests).

- [ ] **Step 8: Commit**

```bash
git add apps/web/lib/theme/theme-script.ts apps/web/components/theme/ThemeScript.tsx apps/web/components/theme/ThemeProvider.tsx apps/web/tests/theme/theme-boot.test.ts apps/web/tests/theme/theme-provider.test.tsx
git commit -m "feat(theme): add no-flash boot script and theme provider"
```

---

### Task 5: Fonts and root layout

**Files:**
- Create: `apps/web/app/fonts.ts`
- Modify: `apps/web/app/layout.tsx`
- Delete: `apps/web/public/fonts/NotoNastaliqUrdu.ttf` (and the now-empty `apps/web/public/fonts/` folder; the local TTF is replaced by `next/font` self-hosting)

**Interfaces:**
- Consumes: `ThemeScript`, `ThemeProvider` from Task 4
- Produces: `apps/web/app/fonts.ts` exports `fontVariables: string` containing all seven CSS variable class names; CSS vars `--font-inter`, `--font-literata`, `--font-merriweather`, `--font-atkinson`, `--font-nunito`, `--font-nastaliq`, `--font-lateef` on `<html>`.

- [ ] **Step 1: Create `apps/web/app/fonts.ts`**

```ts
import {
  Atkinson_Hyperlegible,
  Inter,
  Lateef,
  Literata,
  Merriweather,
  Noto_Nastaliq_Urdu,
  Nunito,
} from 'next/font/google';

export const inter = Inter({ subsets: ['latin'], variable: '--font-inter', display: 'swap' });

export const literata = Literata({ subsets: ['latin'], variable: '--font-literata', display: 'swap', preload: false });
export const merriweather = Merriweather({ subsets: ['latin'], variable: '--font-merriweather', display: 'swap', preload: false });
export const atkinsonHyperlegible = Atkinson_Hyperlegible({ subsets: ['latin'], weight: ['400', '700'], variable: '--font-atkinson', display: 'swap', preload: false });
export const nunito = Nunito({ subsets: ['latin'], variable: '--font-nunito', display: 'swap', preload: false });
export const notoNastaliqUrdu = Noto_Nastaliq_Urdu({ subsets: ['arabic'], variable: '--font-nastaliq', display: 'swap', preload: false });
export const lateef = Lateef({ subsets: ['arabic'], weight: '400', variable: '--font-lateef', display: 'swap', preload: false });

export const fontVariables = [
  inter.variable,
  literata.variable,
  merriweather.variable,
  atkinsonHyperlegible.variable,
  nunito.variable,
  notoNastaliqUrdu.variable,
  lateef.variable,
].join(' ');
```

If `npm run build` rejects `Lateef` with a weight error (it may be a variable font on Google Fonts), remove `weight: '400'` from the `Lateef(...)` call; if it rejects an explicit weight for any other font, keep the build error visible and adjust only the offending font's `weight` per its generated type. `next/font/google` downloads fonts at build time — this step needs network access (Codespaces/Vercel have it).

- [ ] **Step 2: Replace `apps/web/app/layout.tsx`**

```tsx
import './globals.css';
import type { Metadata, Viewport } from 'next';
import { fontVariables } from './fonts';
import ThemeProvider from '@/components/theme/ThemeProvider';
import ThemeScript from '@/components/theme/ThemeScript';

export const metadata: Metadata = {
  title: { default: 'Kradle', template: '%s · Kradle' },
  description: 'A calm reading space for long-form work.',
  icons: {
    icon: '/icons/favicon.svg',
    apple: '/icons/web-app-manifest-192x192.png',
  },
  manifest: '/icons/site.webmanifest',
};

export const viewport: Viewport = {
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#FAFAFA' },
    { media: '(prefers-color-scheme: dark)', color: '#18181B' },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="paper" suppressHydrationWarning className={fontVariables}>
      <body>
        <ThemeScript />
        <ThemeProvider>{children}</ThemeProvider>
      </body>
    </html>
  );
}
```

`ThemeScript` is the first node in `<body>` so the attribute is set while the document is still parsing, before any content paints.

- [ ] **Step 3: Remove the superseded local font**

```bash
git rm apps/web/public/fonts/NotoNastaliqUrdu.ttf
```

If `apps/web/public/fonts/.gitkeep` is then the only file, delete it too and let the folder disappear (`git rm apps/web/public/fonts/.gitkeep`).

- [ ] **Step 4: Verify the build (fonts need the Next build pipeline)**

Run: `npm run build`
Expected: build succeeds with no font errors; the route table compiles. (Full page styling may still be inconsistent until Task 7.)

- [ ] **Step 5: Commit**

```bash
git add apps/web/app/fonts.ts apps/web/app/layout.tsx
git add -u apps/web/public/fonts
git commit -m "feat(theme): load Inter and reading fonts with next/font"
```

---

### Task 6: Accessible ThemeSwitcher and settings page

**Files:**
- Create: `apps/web/components/theme/ThemeSwitcher.tsx`
- Modify: `apps/web/app/settings/page.tsx`
- Create: `apps/web/tests/theme/theme-switcher.test.tsx`

**Interfaces:**
- Consumes: `useTheme()` from `@/components/theme/ThemeProvider`; `THEME_NAMES`, `THEMES`, `THEME_META` from `@/lib/theme/tokens`
- Produces: default export `ThemeSwitcher` (client component, no props). Renders one native `<input type="radio" name="kradle-theme">` per theme inside a `<fieldset>` with legend `Reading theme`; each radio's accessible name includes the theme label and description.

- [ ] **Step 1: Write the failing test**

`apps/web/tests/theme/theme-switcher.test.tsx`:

```tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import ThemeProvider from '@/components/theme/ThemeProvider';
import ThemeSwitcher from '@/components/theme/ThemeSwitcher';
import { THEME_STORAGE_KEY } from '@/lib/theme/theme-script';
import { THEME_NAMES } from '@/lib/theme/tokens';

function renderSwitcher() {
  return render(
    <ThemeProvider>
      <ThemeSwitcher />
    </ThemeProvider>,
  );
}

describe('ThemeSwitcher', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.dataset.theme = 'paper';
  });

  it('renders all four themes as radios and reflects the active one', async () => {
    renderSwitcher();
    const radios = screen.getAllByRole('radio');
    expect(radios).toHaveLength(THEME_NAMES.length);
    expect(screen.getByRole('radio', { name: /Paper/ })).toBeChecked();
  });

  it('updates theme on click', async () => {
    const user = userEvent.setup();
    renderSwitcher();
    await user.click(screen.getByRole('radio', { name: /Sepia/ }));
    expect(document.documentElement.dataset.theme).toBe('sepia');
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('sepia');
    expect(screen.getByRole('radio', { name: /Sepia/ })).toBeChecked();
  });

  it('is keyboard operable', async () => {
    const user = userEvent.setup();
    renderSwitcher();
    await user.tab();
    expect(screen.getByRole('radio', { name: /Paper/ })).toHaveFocus();
    await user.keyboard('{ArrowDown}');
    expect(screen.getByRole('radio', { name: /Sepia/ })).toBeChecked();
    expect(document.documentElement.dataset.theme).toBe('sepia');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm test -- tests/theme/theme-switcher.test.tsx`
Expected: FAIL — cannot resolve `@/components/theme/ThemeSwitcher`.

- [ ] **Step 3: Implement `apps/web/components/theme/ThemeSwitcher.tsx`**

Requirements for the markup:
- `<fieldset>` with `<legend className="sr-only">Reading theme</legend>` and a responsive grid (`grid gap-3 sm:grid-cols-2`) of `<label>` elements, one per `THEME_NAMES`.
- Each label contains a real `<input type="radio" name="kradle-theme" value={name} checked={theme === name} onChange={() => setTheme(name)} className="sr-only peer" />`, a 40px circular swatch `<span>` with `style={{ backgroundColor: THEMES[name].canvas, borderColor: THEMES[name].line }}` and an inner dot in `THEMES[name].ink`/`THEMES[name].accent` (pure decoration, `aria-hidden="true"`), the `THEME_META[name].label` in `font-semibold text-ink`, and `THEME_META[name].description` in `text-sm text-muted`.
- Outer label card classes include `peer-checked:border-accent peer-checked:ring-2 peer-checked:ring-accent peer-focus-visible:ring-2 peer-focus-visible:ring-accent peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-canvas` plus `cursor-pointer rounded-2xl border border-line bg-surface p-4 transition-colors`.
- Because the native radios are in DOM order `paper, sepia, charcoal, oled`, arrow keys and Tab behave as the test expects.

- [ ] **Step 4: Update `apps/web/app/settings/page.tsx`**

- Remove the `themes` const array and the hardcoded theme grid section.
- Import `ThemeSwitcher from '@/components/theme/ThemeSwitcher'` and render `<ThemeSwitcher />` inside the existing theme section (keep the page a server component; only `ThemeSwitcher` is a client component).
- Change the header copy from "Persistence will be connected when account settings are wired." to "Your theme is saved on this device and will sync to your account soon." (account sync arrives in Milestone 2).
- Leave the rest of the page's classes for Task 7 (only remove references to the deleted `themes` const now so TypeScript compiles).

- [ ] **Step 5: Run tests to verify they pass**

Run: `npm test -- tests/theme/theme-switcher.test.tsx`
Expected: PASS (3 tests).

- [ ] **Step 6: Commit**

```bash
git add apps/web/components/theme/ThemeSwitcher.tsx apps/web/app/settings/page.tsx apps/web/tests/theme/theme-switcher.test.tsx
git commit -m "feat(theme): add accessible theme switcher on settings"
```

---

### Task 7: Migrate existing pages to semantic tokens

**Files:**
- Create: `apps/web/tests/theme/no-legacy-styles.test.ts`
- Modify: `apps/web/app/page.tsx`
- Modify: `apps/web/app/dashboard/page.tsx`
- Modify: `apps/web/app/settings/page.tsx`
- Modify: `apps/web/app/(auth)/login/page.tsx`
- Modify: `apps/web/app/(auth)/register/page.tsx`
- Modify: `apps/web/components/dashboard/ImportPanel.tsx`

Do **not** modify `apps/web/app/reader/[id]/page.tsx` or `apps/web/components/reader/ReaderControls.tsx` — they use their own `--reader-*` variables and are replaced in Milestone 3.

**Interfaces:**
- Consumes: Tailwind semantic colors from Task 3
- Produces: no legacy global CSS vars, no `stone-*`, no `bg-white`, no green status text, no terracotta hex/shadows in `app/` or `components/`

- [ ] **Step 1: Write the failing banned-pattern scan**

`apps/web/tests/theme/no-legacy-styles.test.ts`:

```ts
import { readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { expect, it } from 'vitest';

const ROOT = process.cwd();
const BANNED = [
  'var(--background)',
  'var(--foreground)',
  'var(--muted)',
  'var(--line)',
  'var(--accent)',
  'var(--accent-deep)',
  'stone-',
  'bg-white',
  'text-green-700',
  'Trebuchet',
  '#b6573f',
  '#873d2e',
];

function collect(dir: string, out: string[] = []): string[] {
  for (const entry of readdirSync(dir)) {
    const full = path.join(dir, entry);
    if (statSync(full).isDirectory()) collect(full, out);
    else if (/\.(tsx?|css)$/.test(entry)) out.push(full);
  }
  return out;
}

it('has no legacy or hardcoded colors in app/ and components/', () => {
  const files = [...collect(path.join(ROOT, 'app')), ...collect(path.join(ROOT, 'components'))];
  const violations: string[] = [];
  for (const file of files) {
    const lines = readFileSync(file, 'utf8').split(/\r?\n/);
    lines.forEach((line, index) => {
      for (const pattern of BANNED) {
        if (line.includes(pattern)) {
          violations.push(`${path.relative(ROOT, file)}:${index + 1} [${pattern}] ${line.trim()}`);
        }
      }
    });
  }
  expect(violations).toEqual([]);
});
```

Note: `--reader-*` variables do not match any banned string, so the reader placeholder files are allowed. If `app/globals.css` contains a banned string in a comment or hex (e.g. lowercase terracotta in a comment), remove the comment rather than weakening the test.

- [ ] **Step 2: Run test to verify it fails**

Run: `npm test -- tests/theme/no-legacy-styles.test.ts`
Expected: FAIL with a list of violations across landing, dashboard, settings, auth pages, and `ImportPanel.tsx`.

- [ ] **Step 3: Apply the mapping to the six files**

Mapping (apply everywhere in those files):

| Old | New |
|---|---|
| `text-[var(--foreground)]` | `text-ink` |
| `text-[var(--muted)]` | `text-muted` |
| `text-[var(--accent)]`, `text-[var(--accent-deep)]` | `text-accent-text` |
| `text-white` (on filled primary buttons) | `text-primary-fg` |
| `text-white` (`file:text-white`) | `file:text-primary-fg` |
| `bg-[var(--accent)]` | `bg-primary` |
| `hover:bg-[var(--accent-deep)]`, `bg-[var(--accent-deep)]` | `hover:bg-primary-hover` / `bg-primary-hover` |
| `border-[var(--line)]` | `border-line` |
| `hover:border-[var(--accent)]` | `hover:border-accent` |
| `focus:border-[var(--accent)]` | `focus:border-accent` |
| `bg-white`, `bg-white/60` | `bg-surface` |
| `bg-stone-50` | `bg-canvas` |
| `border-stone-200` | `border-line` |
| `text-stone-600`, `text-stone-500` | `text-muted` |
| `text-stone-900` | `text-ink` |
| `shadow-[0_8px_24px_rgba(135,61,46,0.18)]` and any terracotta/`rgba(135,61,46,…)` shadows | remove the class |
| `text-green-700` (engine online / processed) | `text-accent-text` |
| error text using `text-[var(--accent-deep)]` or `text-[var(--accent)]` | `text-ink` (keep `font-semibold`, `role="alert"` stays) |

Additional rules:
- Filled primary buttons become `bg-primary text-primary-fg transition-colors hover:bg-primary-hover` (drop `hover:-translate-y-0.5` where it is pure decoration on reading surfaces is optional; keep it on the landing hero CTA only if desired).
- Any element with bare `outline-none` and no replacement gets `focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-canvas`. Form inputs use `border-line bg-surface` (or `border-input` for a stronger boundary) and `focus:border-accent focus-visible:ring-2 focus-visible:ring-accent`.
- Auth pages: section `bg-canvas`, card `border-line bg-surface`, heading `text-ink`, body copy `text-muted`, add heading `font-sans` default.
- Landing/dashboard secondary buttons: `border border-line text-ink hover:border-accent hover:text-accent-text`.
- `ImportPanel` tab buttons: active `bg-primary text-primary-fg`, inactive `text-muted hover:text-ink`. File input button uses `file:bg-primary file:text-primary-fg`. Container `border-line bg-surface`.
- The only Tailwind color classes allowed for chrome are the semantic tokens plus `transparent`, `currentColor`, `inherit`; no `slate-*`, `zinc-*`, `gray-*`, `stone-*`, `green-*`, `red-*` palettes. (`ThemeSwitcher` inline swatch styles are fine.)
- Keep page structure, copy, links, and form behavior unchanged.

- [ ] **Step 4: Run the scan and the full test suite**

Run: `npm test`
Expected: all test files pass, `no-legacy-styles.test.ts` reports zero violations.

- [ ] **Step 5: Commit**

```bash
git add apps/web/tests/theme/no-legacy-styles.test.ts apps/web/app/page.tsx apps/web/app/dashboard/page.tsx apps/web/app/settings/page.tsx "apps/web/app/(auth)/login/page.tsx" "apps/web/app/(auth)/register/page.tsx" apps/web/components/dashboard/ImportPanel.tsx
git commit -m "refactor(web): migrate existing pages to semantic theme tokens"
```

---

### Task 8: Full verification and definition-of-done check

**Files:** none (verification only)

- [ ] **Step 1: Run the full automated gate**

From `apps/web`:

```bash
npm test
npm run lint
npx tsc --noEmit
npm run build
```

Expected: tests all pass; lint exits 0 (no errors; warnings reviewed); `tsc` exits 0; `next build` succeeds and lists the existing routes.

- [ ] **Step 2: Manual smoke check (dev server)**

Run `npm run dev`, open `http://localhost:3000/settings`, then verify:

1. Theme picker shows Paper, Sepia, Charcoal, OLED; clicking each changes the page background/text immediately and the selected radio moves.
2. Pick Sepia, hard reload (Ctrl+Shift+R): page paints Sepia with no Paper flash; `<html data-theme="sepia">` in devtools.
3. In devtools set `localStorage['kradle-theme']='neon'` and reload: page paints Paper and logs no console errors.
4. Visit `/`, `/dashboard`, `/login`, `/register`: all pages follow the active theme; no white cards in Charcoal/OLED and no dark-on-dark text.
5. Tab through `/settings`: focus ring is visible on theme radios.

- [ ] **Step 3: Commit any residual fixes (if any), then hand off**

If Step 1/2 required edits, commit them as `fix(theme): …`. Milestone 0 is done when the automated gate is green, the smoke check passes, and the contrast/sync/legacy tests exist and pass. Next: write the Milestone 1 (engine) plan.
