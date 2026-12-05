import { useForm } from '@mantine/form';
import { Button, Checkbox, Group, Paper, Stack, TextInput, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { invitationApi, type InvitationRequest } from '../lib/api';

export function InvitationForm({ groups }: { groups: string[] }) {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const form = useForm<InvitationRequest>({
    initialValues: {
      email: '',
      first_name: '',
      last_name: '',
      groups: [],
      locale: 'en',
    },
    validate: {
      email: (value) => (/^\S+@\S+$/.test(value) ? null : t('form.invalidEmail')),
      first_name: (value) => (value.length < 2 ? t('form.nameTooShort') : null),
      last_name: (value) => (value.length < 2 ? t('form.nameTooShort') : null),
      groups: (value) => (value.length === 0 ? t('form.accessRequired') : null),
    },
  });

  const createInvitation = useMutation({
    mutationFn: invitationApi.createInvitation,
    onSuccess: () => {
      notifications.show({ message: t('form.sent'), color: 'forest' });
      form.reset();
      queryClient.invalidateQueries({ queryKey: ['invitations'] });
    },
    onError: () => {
      notifications.show({ message: t('form.failed'), color: 'red' });
    },
  });

  return (
    <Paper radius={24} p="xl" withBorder shadow="sm">
      <Title order={2} size="h4" mb="md">{t('form.title')}</Title>
      <form onSubmit={form.onSubmit((values) => createInvitation.mutate({ ...values, locale: i18n.language.startsWith('fr') ? 'fr' : 'en' }))}>
        <Stack>
          <TextInput
            required
            label={t('form.email')}
            placeholder="ada@taram.ca"
            {...form.getInputProps('email')}
          />
          <Group grow align="flex-start">
            <TextInput required label={t('form.firstName')} {...form.getInputProps('first_name')} />
            <TextInput required label={t('form.lastName')} {...form.getInputProps('last_name')} />
          </Group>
          <Checkbox.Group label={t('form.access')} withAsterisk {...form.getInputProps('groups')}>
            <Stack gap="xs" mt="xs">
              {groups.map((group) => (
                <Checkbox key={group} value={group} label={group} />
              ))}
            </Stack>
          </Checkbox.Group>
          <Button type="submit" loading={createInvitation.isPending} fullWidth mt="sm">
            {t('form.send')}
          </Button>
        </Stack>
      </form>
    </Paper>
  );
}
