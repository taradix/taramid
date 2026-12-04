import type { ReactNode } from 'react';
import { render } from '@testing-library/react';
import { MantineProvider } from '@mantine/core';
import { theme } from '../theme';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Renders with the providers App.tsx sets up, a fresh query cache per test, and
// Mantine in test mode (no transitions or portals).
export function renderWithProviders(ui: ReactNode) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MantineProvider theme={theme} env="test">{ui}</MantineProvider>
    </QueryClientProvider>,
  );
}
