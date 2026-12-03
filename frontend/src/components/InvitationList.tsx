import { Table, Group, Badge, ActionIcon, Tooltip } from '@mantine/core';
import { IconRefresh, IconTrash } from '@tabler/icons-react';
import { notifications } from '@mantine/notifications';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { invitationApi } from '../lib/api';
import { format } from 'date-fns';

const statusColors = {
  pending: 'yellow',
  accepted: 'green',
  expired: 'red',
} as const;

export function InvitationList() {
  const queryClient = useQueryClient();

  const { data: invitations, isLoading } = useQuery({
    queryKey: ['invitations'],
    queryFn: invitationApi.getInvitations,
  });

  const resendInvitation = useMutation({
    mutationFn: invitationApi.resendInvitation,
    onSuccess: () => {
      notifications.show({
        title: 'Success',
        message: 'Invitation resent successfully',
        color: 'green',
      });
      queryClient.invalidateQueries({ queryKey: ['invitations'] });
    },
  });

  const revokeInvitation = useMutation({
    mutationFn: invitationApi.revokeInvitation,
    onSuccess: () => {
      notifications.show({
        title: 'Success',
        message: 'Invitation revoked successfully',
        color: 'green',
      });
      queryClient.invalidateQueries({ queryKey: ['invitations'] });
    },
  });

  if (isLoading) {
    return <div>Loading...</div>;
  }

  return (
    <Table>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Email</Table.Th>
          <Table.Th>Status</Table.Th>
          <Table.Th>Created</Table.Th>
          <Table.Th>Expires</Table.Th>
          <Table.Th>Actions</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {invitations?.map((invitation) => (
          <Table.Tr key={invitation.id}>
            <Table.Td>{invitation.email}</Table.Td>
            <Table.Td>
              <Badge color={statusColors[invitation.status]}>
                {invitation.status}
              </Badge>
            </Table.Td>
            <Table.Td>
              {format(new Date(invitation.createdAt), 'PPp')}
            </Table.Td>
            <Table.Td>
              {format(new Date(invitation.expiresAt), 'PPp')}
            </Table.Td>
            <Table.Td>
              <Group gap="xs">
                {invitation.status === 'pending' && (
                  <>
                    <Tooltip label="Resend Invitation">
                      <ActionIcon
                        variant="light"
                        color="blue"
                        onClick={() => resendInvitation.mutate(invitation.id)}
                        loading={resendInvitation.isPending}
                      >
                        <IconRefresh size={16} />
                      </ActionIcon>
                    </Tooltip>
                    <Tooltip label="Revoke Invitation">
                      <ActionIcon
                        variant="light"
                        color="red"
                        onClick={() => revokeInvitation.mutate(invitation.id)}
                        loading={revokeInvitation.isPending}
                      >
                        <IconTrash size={16} />
                      </ActionIcon>
                    </Tooltip>
                  </>
                )}
              </Group>
            </Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
} 