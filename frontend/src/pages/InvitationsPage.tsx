import { Grid, Paper, Text, Title } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { InvitationForm } from '../components/InvitationForm';
import { InvitationList } from '../components/InvitationList';
import { invitationApi } from '../lib/api';

export function InvitationsPage() {
  const { t } = useTranslation();
  const { data: groups } = useQuery({ queryKey: ['groups'], queryFn: invitationApi.getGroups });

  if (!groups) {
    return null;
  }

  if (groups.length === 0) {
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
        <InvitationForm groups={groups} />
      </Grid.Col>
      <Grid.Col span={{ base: 12, md: 7 }}>
        <InvitationList />
      </Grid.Col>
    </Grid>
  );
}
