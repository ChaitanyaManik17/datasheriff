import type { Metadata } from 'next';
import { headers } from 'next/headers';
import './globals.css';

const title = 'DataSheriff · Autonomous Data Incident Command';
const description = 'DataSheriff uses DataHub context to detect, investigate, fix, and permanently remember data incidents.';

export async function generateMetadata(): Promise<Metadata> {
  const requestHeaders = await headers();
  const host = requestHeaders.get('x-forwarded-host') ?? requestHeaders.get('host') ?? 'localhost:3000';
  const protocol = requestHeaders.get('x-forwarded-proto') ?? (host.startsWith('localhost') ? 'http' : 'https');
  const imageUrl = new URL('/og.png', `${protocol}://${host}`);

  return {
    title,
    description,
    keywords: ['DataHub', 'data quality', 'AI agents', 'data lineage', 'incident response'],
    openGraph: {
      title,
      description,
      type: 'website',
      images: [{ url: imageUrl, width: 1672, height: 941, alt: 'DataSheriff context graph incident response loop' }],
    },
    twitter: { card: 'summary_large_image', title, description, images: [imageUrl] },
  };
}

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-background font-sans text-slate-100 antialiased">{children}</body>
    </html>
  );
}
