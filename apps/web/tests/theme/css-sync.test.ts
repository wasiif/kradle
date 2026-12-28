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
