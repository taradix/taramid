import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { initKeycloak, isAuthenticated } from './lib/keycloak';
import App from './App';

vi.mock('./lib/keycloak', () => ({
  initKeycloak: vi.fn(),
  isAuthenticated: vi.fn(),
  login: vi.fn(),
  logout: vi.fn(),
  hasRole: vi.fn(),
  getUserName: vi.fn(),
  resetPasswordUrl: vi.fn(),
}));

describe('App', () => {
  it('asks anonymous users to log in', async () => {
    vi.mocked(initKeycloak).mockResolvedValue(false);
    vi.mocked(isAuthenticated).mockReturnValue(false);
    render(<App />);
    expect(await screen.findByRole('button', { name: 'Sign in with Taram' })).toBeInTheDocument();
  });
});
