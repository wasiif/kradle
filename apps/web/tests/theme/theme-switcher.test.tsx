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
