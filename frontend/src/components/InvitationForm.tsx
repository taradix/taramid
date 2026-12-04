import { useForm } from '@mantine/form';
import { TextInput, Button, MultiSelect, Stack, Paper, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { invitationApi, type InvitationRequest } from '../lib/api';
import { useMutation, useQueryClient } from '@tanstack/react-query';

const roles = [
  { value: 'user', label: 'User' },
  { value: 'admin', label: 'Administrator' },
];

export function InvitationForm() {
  const queryClient = useQueryClient();
  const form = useForm<InvitationRequest>({
    initialValues: {
      email: '',
      first_name: '',
      last_name: '',
      roles: [],
    },
    validate: {
      email: (value) => (/^\S+@\S+$/.test(value) ? null : 'Invalid email'),
      first_name: (value) => (value.length < 2 ? 'First name must have at least 2 characters' : null),
      last_name: (value) => (value.length < 2 ? 'Last name must have at least 2 characters' : null),
      roles: (value) => (value.length === 0 ? 'Select at least one role' : null),
    },
  });

  const createInvitation = useMutation({
    mutationFn: invitationApi.createInvitation,
    onSuccess: () => {
      notifications.show({
        title: 'Success',
        message: 'Invitation sent successfully',
        color: 'green',
      });
      form.reset();
      queryClient.invalidateQueries({ queryKey: ['invitations'] });
    },
    onError: () => {
      notifications.show({
        title: 'Error',
        message: 'Failed to send invitation',
        color: 'red',
      });
    },
  });

  const handleSubmit = (values: InvitationRequest) => {
    createInvitation.mutate(values);
  };

  return (
    <Paper shadow="sm" p="xl" withBorder>
      <Title order={2} mb="md">Invite New User</Title>
      <form onSubmit={form.onSubmit(handleSubmit)}>
        <Stack>
          <TextInput
            required
            label="Email"
            placeholder="user@example.com"
            {...form.getInputProps('email')}
          />
          <TextInput
            required
            label="First Name"
            placeholder="John"
            {...form.getInputProps('first_name')}
          />
          <TextInput
            required
            label="Last Name"
            placeholder="Doe"
            {...form.getInputProps('last_name')}
          />
          <MultiSelect
            required
            label="Roles"
            placeholder="Select roles"
            data={roles}
            {...form.getInputProps('roles')}
          />
          <Button
            type="submit"
            loading={createInvitation.isPending}
            fullWidth
            mt="md"
          >
            Send Invitation
          </Button>
        </Stack>
      </form>
    </Paper>
  );
} 