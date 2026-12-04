import { Anchor, Button, Center, Image, Paper, Stack, Text, Title } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import { login, resetPasswordUrl } from '../lib/keycloak';

export function LoginPage() {
  const { t } = useTranslation();

  return (
    <Center py="xl">
      <Paper radius={24} p="xl" withBorder shadow="sm" w="100%" maw={420}>
        <Stack align="center" gap="md">
          <Image src="/logo.svg" alt="" w={72} h={72} />
          <Title order={2}>{t('login.title')}</Title>
          <Text c="dimmed" ta="center">{t('login.description')}</Text>
          <Button fullWidth size="md" onClick={() => login()}>{t('login.signIn')}</Button>
          <Anchor size="sm" href={resetPasswordUrl()}>{t('login.forgot')}</Anchor>
        </Stack>
      </Paper>
    </Center>
  );
}
