import './globals.css';
import Link from 'next/link';
import type { ReactNode } from 'react';
export const metadata = { title: 'Awareness RAG', description: 'Pinned Personal Knowledge Workspace' };
export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body><nav className="border-b border-slate-700 bg-slate-950/80 p-4"><div className="mx-auto flex max-w-7xl items-center gap-5"><Link href="/" className="text-xl font-bold text-sky-300">Awareness RAG</Link><Link href="/documents">Documents</Link><Link href="/ask">Ask</Link><Link href="/debug">Debug Trace</Link></div></nav>{children}</body></html>;
}
