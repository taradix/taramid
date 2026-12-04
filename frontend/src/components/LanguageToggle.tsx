import { Button } from '@mantine/core';
import { useTranslation } from 'react-i18next';

export function LanguageToggle() {
  const { t, i18n } = useTranslation();
  const isFrench = i18n.language.startsWith('fr');

  return (
    <Button variant="default" size="xs" aria-label={t('language.toggle')} onClick={() => i18n.changeLanguage(isFrench ? 'en' : 'fr')}>
      {isFrench ? 'EN' : 'FR'}
    </Button>
  );
}
