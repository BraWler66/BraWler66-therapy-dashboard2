import type { Metadata, Viewport } from 'next';
import { Anybody, Hanken_Grotesk } from 'next/font/google';
import { Scene } from '@/components/scene/Scene';
import { Notices } from '@/components/ui/Notices';
import { PRODUCT } from '@/lib/brand';
import './globals.css';

// Anybody has a width axis, so headings can breathe in and out
const display = Anybody({ subsets: ['latin'], axes: ['wdth'], variable: '--font-display' });
const body = Hanken_Grotesk({ subsets: ['latin'], variable: '--font-body' });

export const metadata: Metadata = {
  title: { default: `${PRODUCT}: a mind that listens`, template: `%s | ${PRODUCT}` },
  description: 'An AI presence that listens, understands and guides you through a therapy session, on the web and in VR.',
};
export const viewport: Viewport = { themeColor: '#04100f' };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-time="night" className={`${display.variable} ${body.variable}`}>
      <body>
        <Scene />
        {children}
        <Notices />
      </body>
    </html>
  );
}
