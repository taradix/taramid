import { createTheme, type MantineColorsTuple } from '@mantine/core';

// Greens of the taram.ca logo, #2e6138 at the primary shade.
const forest: MantineColorsTuple = [
  '#edf5ee', '#dbe9dd', '#b5d3ba', '#8cbb94', '#69a674',
  '#4f8f5b', '#3b7a47', '#2e6138', '#1f4a28', '#002911',
];

export const theme = createTheme({
  primaryColor: 'forest',
  primaryShade: 7,
  colors: { forest },
  defaultRadius: 'md',
  fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", "Noto Sans", Arial, sans-serif',
  headings: { fontWeight: '700' },
});
