import { useEffect, useState } from 'react';
import { Center, Loader, MantineProvider } from '@mantine/core';
import { Notifications } from '@mantine/notifications';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from './components/Layout';
import { initKeycloak, isAuthenticated } from './lib/keycloak';
import { InvitationsPage } from './pages/InvitationsPage';
import { LoginPage } from './pages/LoginPage';
import { theme } from './theme';

const queryClient = new QueryClient();

function App() {
  const [isInitialized, setIsInitialized] = useState(false);

  useEffect(() => {
    initKeycloak()
      .then(() => setIsInitialized(true))
      .catch(console.error);
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <MantineProvider theme={theme}>
        <Notifications />
        {!isInitialized ? (
          <Center mih="100vh"><Loader /></Center>
        ) : (
          <BrowserRouter>
            <Layout>
              <Routes>
                <Route
                  path="/invitations"
                  element={isAuthenticated() ? <InvitationsPage /> : <Navigate to="/login" replace />}
                />
                <Route
                  path="/login"
                  element={isAuthenticated() ? <Navigate to="/invitations" replace /> : <LoginPage />}
                />
                <Route path="/" element={<Navigate to="/invitations" replace />} />
              </Routes>
            </Layout>
          </BrowserRouter>
        )}
      </MantineProvider>
    </QueryClientProvider>
  );
}

export default App;
