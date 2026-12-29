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
    const relative = path.relative(ROOT, file).replaceAll('\\', '/');
    // Reader placeholder is rebuilt in Milestone 3 and intentionally untouched here.
    if (relative === 'app/reader/[id]/page.tsx' || relative === 'components/reader/ReaderControls.tsx') continue;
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
