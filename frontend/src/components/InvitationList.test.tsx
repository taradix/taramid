import { describe, expect, it, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { invitationApi, type InvitationResponse } from '../lib/api';
import { renderWithProviders } from '../test/utils';
import { InvitationList } from './InvitationList';

vi.mock('../lib/api', () => ({
  invitationApi: { getInvitations: vi.fn(), resendInvitation: vi.fn(), revokeInvitation: vi.fn() },
}));

const invitations: InvitationResponse[] = [
  { id: 'p1', email: 'pending@example.com', groups: ['grafana'], status: 'pending', accepted_at: null, created: '2026-12-01T10:00:00Z', expires_at: '2026-12-08T10:00:00Z' },
  { id: 'a1', email: 'accepted@example.com', groups: ['grafana'], status: 'accepted', accepted_at: '2026-11-02T10:00:00Z', created: '2026-11-01T10:00:00Z', expires_at: '2026-11-08T10:00:00Z' },
];

describe('InvitationList', () => {
  it('lists the invitations', async () => {
    vi.mocked(invitationApi.getInvitations).mockResolvedValue(invitations);
    renderWithProviders(<InvitationList />);
    expect(await screen.findByText('pending@example.com')).toBeInTheDocument();
    expect(screen.getByText('accepted@example.com')).toBeInTheDocument();
  });

  it('offers resend and revoke only for pending invitations', async () => {
    vi.mocked(invitationApi.getInvitations).mockResolvedValue(invitations);
    renderWithProviders(<InvitationList />);
    await screen.findByText('pending@example.com');
    expect(screen.getAllByRole('button', { name: 'Resend' })).toHaveLength(1);
    expect(screen.getAllByRole('button', { name: 'Revoke' })).toHaveLength(1);
  });

  it('revokes a pending invitation', async () => {
    vi.mocked(invitationApi.getInvitations).mockResolvedValue(invitations);
    vi.mocked(invitationApi.revokeInvitation).mockResolvedValue(undefined);
    renderWithProviders(<InvitationList />);
    await screen.findByText('pending@example.com');
    await userEvent.click(screen.getByRole('button', { name: 'Revoke' }));
    await vi.waitFor(() => expect(invitationApi.revokeInvitation).toHaveBeenCalled());
    expect(vi.mocked(invitationApi.revokeInvitation).mock.calls[0][0]).toBe('p1');
  });
});
