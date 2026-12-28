import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';

it('renders with jest-dom matchers', () => {
  render(<p>Kradle</p>);
  expect(screen.getByText('Kradle')).toBeInTheDocument();
});
