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
