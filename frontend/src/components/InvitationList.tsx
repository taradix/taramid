import { Badge, Button, Card, Group, Paper, Stack, Text, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { formatDistanceToNow } from 'date-fns';
import { enUS, fr } from 'date-fns/locale';
import { useTranslation } from 'react-i18next';
import { invitationApi, type InvitationResponse } from '../lib/api';

const statusColors = {
  pending: 'yellow',
  accepted: 'forest',
  expired: 'gray',
} as const;

export function InvitationList() {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const locale = i18n.language.startsWith('fr') ? fr : enUS;
  const when = (date: string) => formatDistanceToNow(new Date(date), { addSuffix: true, locale });

  const { data: invitations, isLoading } = useQuery({
    queryKey: ['invitations'],
    queryFn: invitationApi.getInvitations,
  });

  const onSuccess = (message: string) => () => {
    notifications.show({ message, color: 'forest' });
    queryClient.invalidateQueries({ queryKey: ['invitations'] });
  };
  const resendInvitation = useMutation({ mutationFn: invitationApi.resendInvitation, onSuccess: onSuccess(t('list.resent')) });
  const revokeInvitation = useMutation({ mutationFn: invitationApi.revokeInvitation, onSuccess: onSuccess(t('list.revoked')) });

  const detail = (invitation: InvitationResponse) => {
    if (invitation.status === 'accepted' && invitation.accepted_at) {
      return t('list.accepted', { when: when(invitation.accepted_at) });
    }
    return invitation.status === 'pending' ? t('list.expires', { when: when(invitation.expires_at) }) : null;
  };

  return (
    <Paper radius={24} p="xl" withBorder shadow="sm">
      <Title order={2} size="h4" mb="md">
        {t('list.title')}{invitations ? ` (${invitations.length})` : ''}
      </Title>
      {isLoading ? null : invitations?.length ? (
        <Stack gap="sm">
          {invitations.map((invitation) => (
            <Card key={invitation.id} withBorder radius="lg" padding="md">
              <Group justify="space-between" wrap="nowrap">
                <Text fw={600} truncate>{invitation.email}</Text>
                <Badge color={statusColors[invitation.status]} variant="light">
                  {t(`list.status.${invitation.status}`)}
                </Badge>
              </Group>
              <Text size="sm" mt={4}>{invitation.roles.map((role) => t(`roles.${role}`)).join(' · ')}</Text>
              <Group justify="space-between" mt="xs">
                <Text size="sm" c="dimmed">{detail(invitation)}</Text>
                {invitation.status === 'pending' && (
                  <Group gap="xs">
                    <Button size="xs" variant="light" loading={resendInvitation.isPending} onClick={() => resendInvitation.mutate(invitation.id)}>
                      {t('list.resend')}
                    </Button>
                    <Button size="xs" variant="subtle" color="red" loading={revokeInvitation.isPending} onClick={() => revokeInvitation.mutate(invitation.id)}>
                      {t('list.revoke')}
                    </Button>
                  </Group>
                )}
              </Group>
            </Card>
          ))}
        </Stack>
      ) : (
        <Text c="dimmed">{t('list.empty')}</Text>
      )}
    </Paper>
  );
}
