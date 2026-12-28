import './globals.css';
import type { Metadata, Viewport } from 'next';
import { fontVariables } from './fonts';
import ThemeProvider from '@/components/theme/ThemeProvider';
import ThemeScript from '@/components/theme/ThemeScript';

export const metadata: Metadata = {
  title: { default: 'Kradle', template: '%s · Kradle' },
  description: 'A calm reading space for long-form work.',
  icons: {
    icon: '/icons/favicon.svg',
    apple: '/icons/web-app-manifest-192x192.png',
  },
  manifest: '/icons/site.webmanifest',
};

export const viewport: Viewport = {
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#FAFAFA' },
    { media: '(prefers-color-scheme: dark)', color: '#18181B' },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="paper" suppressHydrationWarning className={fontVariables}>
      <body>
        <ThemeScript />
        <ThemeProvider>{children}</ThemeProvider>
      </body>
    </html>
  );
}
