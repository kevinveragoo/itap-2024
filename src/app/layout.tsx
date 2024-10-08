import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import { GlobalContextProvider } from '../context_store/global_context';
import './globals.css';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'ASTAR BC',
  description: 'ASTAR Battery Centre demo for ITAP 2024.',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang='en'>
      <body className={inter.className}>
        <GlobalContextProvider>{children}</GlobalContextProvider>
      </body>
    </html>
  );
}
