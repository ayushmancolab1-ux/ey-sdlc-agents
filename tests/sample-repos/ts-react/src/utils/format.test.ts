import { describe, expect, it } from 'vitest';
import { formatPrice } from './format';

// STORY-7
describe('formatPrice', () => {
  it('formats two decimals', () => {
    expect(formatPrice(1)).toBe('$1.00');
  });
});
