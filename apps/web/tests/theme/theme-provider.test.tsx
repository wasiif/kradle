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
