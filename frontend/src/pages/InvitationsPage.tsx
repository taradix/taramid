import { Grid, Paper, Text, Title } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import { InvitationForm } from '../components/InvitationForm';
import { InvitationList } from '../components/InvitationList';
import { hasRole } from '../lib/keycloak';

export function InvitationsPage() {
  const { t } = useTranslation();

  if (!hasRole('admin')) {
    return (
      <Paper radius={24} p="xl" withBorder shadow="sm">
        <Title order={2} size="h4" c="red">{t('denied.title')}</Title>
        <Text mt="xs">{t('denied.description')}</Text>
      </Paper>
    );
  }

  return (
    <Grid gutter="lg">
      <Grid.Col span={{ base: 12, md: 5 }}>
        <InvitationForm />
      </Grid.Col>
      <Grid.Col span={{ base: 12, md: 7 }}>
        <InvitationList />
      </Grid.Col>
    </Grid>
  );
}
