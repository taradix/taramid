import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { InternalAxiosRequestConfig } from 'axios';
import { getToken } from './keycloak';
import api, { invitationApi } from './api';

vi.mock('./keycloak', () => ({ getToken: vi.fn() }));

const adapter = vi.fn(async (config: InternalAxiosRequestConfig) => ({
  data: [],
  status: 200,
  statusText: 'OK',
  headers: {},
  config,
}));
api.defaults.adapter = adapter;

beforeEach(() => {
  adapter.mockClear();
});

describe('api', () => {
  it('sends the Keycloak token as a bearer token', async () => {
    vi.mocked(getToken).mockReturnValue('abc');
    await invitationApi.getInvitations();
    expect(adapter.mock.calls[0][0].headers.Authorization).toBe('Bearer abc');
  });

  it('sends no authorization header without a token', async () => {
    vi.mocked(getToken).mockReturnValue(undefined);
    await invitationApi.getInvitations();
    expect(adapter.mock.calls[0][0].headers.Authorization).toBeUndefined();
  });

  it('revokes an invitation with DELETE', async () => {
    await invitationApi.revokeInvitation('42');
    expect(adapter.mock.calls[0][0]).toMatchObject({ method: 'delete', url: '/api/invitations/42' });
  });
});
