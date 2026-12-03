import { Container, Title, Stack, Paper } from '@mantine/core';
import { InvitationForm } from '../components/InvitationForm';
import { InvitationList } from '../components/InvitationList';
import { hasRole } from '../lib/keycloak';

export function InvitationsPage() {
  if (!hasRole('admin')) {
    return (
      <Container>
        <Paper shadow="sm" p="xl" withBorder>
          <Title order={2} c="red">Access Denied</Title>
          <p>You need admin privileges to access this page.</p>
        </Paper>
      </Container>
    );
  }

  return (
    <Container size="lg">
      <Stack gap="xl">
        <Title order={1}>User Invitations</Title>
        <InvitationForm />
        <Paper shadow="sm" p="xl" withBorder>
          <Title order={2} mb="md">Pending Invitations</Title>
          <InvitationList />
        </Paper>
      </Stack>
    </Container>
  );
} 