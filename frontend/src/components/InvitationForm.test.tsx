import { beforeEach, describe, expect, it, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { invitationApi } from '../lib/api';
import { renderWithProviders } from '../test/utils';
import { InvitationForm } from './InvitationForm';

vi.mock('../lib/api', () => ({ invitationApi: { createInvitation: vi.fn() } }));

beforeEach(() => {
  vi.mocked(invitationApi.createInvitation).mockReset();
});

async function fillNames() {
  await userEvent.type(screen.getByRole('textbox', { name: /First Name/ }), 'Ada');
  await userEvent.type(screen.getByRole('textbox', { name: /Last Name/ }), 'Lovelace');
}

describe('InvitationForm', () => {
  it('rejects an invalid email', async () => {
    renderWithProviders(<InvitationForm />);
    await userEvent.type(screen.getByRole('textbox', { name: /Email/ }), 'nope');
    await fillNames();
    await userEvent.click(screen.getByRole('button', { name: 'Send Invitation' }));

    expect(await screen.findByText('Invalid email')).toBeInTheDocument();
    expect(invitationApi.createInvitation).not.toHaveBeenCalled();
  });

  it('sends the invitation with the selected roles', async () => {
    vi.mocked(invitationApi.createInvitation).mockResolvedValue({
      id: '1', email: 'ada@example.com', status: 'pending', expires_at: '', created: '',
    });
    renderWithProviders(<InvitationForm />);
    await userEvent.type(screen.getByRole('textbox', { name: /Email/ }), 'ada@example.com');
    await fillNames();
    await userEvent.click(screen.getByRole('textbox', { name: /Roles/ }));
    await userEvent.click(await screen.findByRole('option', { name: 'User' }));
    await userEvent.click(screen.getByRole('button', { name: 'Send Invitation' }));

    await vi.waitFor(() => expect(invitationApi.createInvitation).toHaveBeenCalled());
    expect(vi.mocked(invitationApi.createInvitation).mock.calls[0][0]).toEqual({
      email: 'ada@example.com', first_name: 'Ada', last_name: 'Lovelace', roles: ['user'],
    });
  });
});
