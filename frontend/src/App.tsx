import { useEffect, useState } from 'react';
import { MantineProvider } from '@mantine/core';
import { Notifications } from '@mantine/notifications';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { initKeycloak, isAuthenticated, login } from './lib/keycloak';
import { InvitationsPage } from './pages/InvitationsPage';

const queryClient = new QueryClient();

function App() {
  const [isInitialized, setIsInitialized] = useState(false);

  useEffect(() => {
    initKeycloak()
      .then(() => setIsInitialized(true))
      .catch(console.error);
  }, []);

  if (!isInitialized) {
    return <div>Loading...</div>;
  }

  return (
    <QueryClientProvider client={queryClient}>
      <MantineProvider>
        <Notifications />
        <BrowserRouter>
          <Routes>
            <Route
              path="/invitations"
              element={
                isAuthenticated() ? (
                  <InvitationsPage />
                ) : (
                  <Navigate to="/login" replace />
                )
              }
            />
            <Route
              path="/login"
              element={
                isAuthenticated() ? (
                  <Navigate to="/invitations" replace />
                ) : (
                  <button onClick={() => login()}>Login</button>
                )
              }
            />
            <Route path="/" element={<Navigate to="/invitations" replace />} />
          </Routes>
        </BrowserRouter>
      </MantineProvider>
    </QueryClientProvider>
  );
}

export default App;
