import { describe, expect, it, vi } from 'vitest';
import { screen } from '@testing-library/react';
import { hasRole } from '../lib/keycloak';
import { renderWithProviders } from '../test/utils';
import { InvitationsPage } from './InvitationsPage';

vi.mock('../lib/keycloak', () => ({ hasRole: vi.fn() }));
vi.mock('../lib/api', () => ({ invitationApi: { getInvitations: vi.fn().mockResolvedValue([]) } }));

describe('InvitationsPage', () => {
  it('denies access without the admin role', () => {
    vi.mocked(hasRole).mockReturnValue(false);
    renderWithProviders(<InvitationsPage />);
    expect(screen.getByText('Access Denied')).toBeInTheDocument();
  });

  it('shows the invitations to admins', () => {
    vi.mocked(hasRole).mockReturnValue(true);
    renderWithProviders(<InvitationsPage />);
    expect(screen.getByText('User Invitations')).toBeInTheDocument();
  });
});
