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
