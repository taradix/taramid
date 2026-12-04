import type { ReactNode } from 'react';
import { Anchor, Box, Button, Container, Group, Image, Paper, Text, Title } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import { getUserName, isAuthenticated, logout } from '../lib/keycloak';
import { LanguageToggle } from './LanguageToggle';
import background from '../assets/taram.jpeg';

export function Layout({ children }: { children: ReactNode }) {
  const { t } = useTranslation();

  return (
    <Box
      mih="100vh"
      style={{ backgroundColor: 'var(--mantine-color-gray-0)', backgroundImage: `url(${background})`, backgroundSize: 'cover', backgroundPosition: 'center', backgroundAttachment: 'fixed' }}
    >
      <Container size="lg" pt={56} pb="xl">
        <Paper component="header" radius={24} p="lg" withBorder shadow="sm">
          <Group justify="space-between">
            <Group gap="sm">
              <Image src="/logo.svg" alt="" w={44} h={44} />
              <div>
                <Title order={1} size="h3">taram.ca</Title>
                <Text size="sm" c="dimmed">{t('header.subtitle')}</Text>
              </div>
            </Group>
            <Group gap="sm">
              {isAuthenticated() && (
                <>
                  <Text size="sm" fw={500}>{getUserName()}</Text>
                  <Button variant="default" size="xs" onClick={() => logout()}>{t('user.logout')}</Button>
                </>
              )}
              <LanguageToggle />
            </Group>
          </Group>
        </Paper>

        <Box component="main" mt="xl">{children}</Box>

        <Group component="footer" mt={48} gap="xs">
          <Text size="sm" c="white">{t('footer.copyright', { year: new Date().getFullYear() })}</Text>
          <Text size="sm" c="white">•</Text>
          <Anchor size="sm" c="white" href="https://github.com/taradix/taramid" target="_blank" rel="noreferrer">
            {t('footer.code')}
          </Anchor>
        </Group>
      </Container>
    </Box>
  );
}
