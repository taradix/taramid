import { describe, expect, it, vi } from 'vitest';
import { screen } from '@testing-library/react';
import { invitationApi } from '../lib/api';
import { renderWithProviders } from '../test/utils';
import { InvitationsPage } from './InvitationsPage';

vi.mock('../lib/api', () => ({ invitationApi: { getGroups: vi.fn(), getInvitations: vi.fn().mockResolvedValue([]) } }));

describe('InvitationsPage', () => {
  it('denies access without groups to invite to', async () => {
    vi.mocked(invitationApi.getGroups).mockResolvedValue([]);
    renderWithProviders(<InvitationsPage />);
    expect(await screen.findByText('Access denied')).toBeInTheDocument();
  });

  it('offers the groups to invite to', async () => {
    vi.mocked(invitationApi.getGroups).mockResolvedValue(['grafana']);
    renderWithProviders(<InvitationsPage />);
    expect(await screen.findByRole('checkbox', { name: 'grafana' })).toBeInTheDocument();
  });
});
