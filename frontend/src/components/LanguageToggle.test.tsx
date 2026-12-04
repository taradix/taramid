import { describe, expect, it } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '../test/utils';
import { LanguageToggle } from './LanguageToggle';
import i18n from '../i18n';

describe('LanguageToggle', () => {
  it('switches English to French', async () => {
    renderWithProviders(<LanguageToggle />);
    await userEvent.click(screen.getByRole('button', { name: 'Toggle language' }));
    expect(i18n.language).toBe('fr');
  });
});
