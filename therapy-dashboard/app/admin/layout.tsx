'use client';

import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { auth } from '@/lib/api';
import { PRODUCT } from '@/lib/brand';
import { useScene } from '@/lib/scene';

const PAGES = [
  ['/admin/dashboard', 'Overview'],
  ['/admin/users', 'People'],
  ['/admin/sessions', 'Sessions'],
  ['/admin/analytics', 'Activity'],
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [allowed, setAllowed] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  // The ring gives way to a quiet line as soon as there is data to read
  const overview = path === '/admin/dashboard' && !scrolled;
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 80);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);
  useScene({
    form: overview ? 'ring' : 'line', x: overview ? 0.62 : 0, y: overview ? 0.42 : 0.84,
    scale: overview ? 0.62 : 0.7, dawn: 0, glow: overview ? 0.85 : 0.45, speed: 0.7,
  });
  useEffect(() => {
    if (auth.role() === 'admin') setAllowed(true);
    else router.replace('/login');
  }, [router]);

  if (!allowed) return null;
  return (
    <div className="mx-auto max-w-[84rem] px-5 pb-20 md:px-10">
      <header className="flex flex-wrap items-center justify-between gap-x-8 gap-y-2 py-4">
        <Link href="/admin/dashboard" className="font-display text-xl font-semibold">{PRODUCT}</Link>
        <nav aria-label="Admin" className="order-last flex w-full gap-x-6 overflow-x-auto sm:order-none sm:w-auto">
          {PAGES.map(([href, label]) => (
            <Link key={href} href={href} aria-current={path === href ? 'page' : undefined} className={`flex min-h-[2.75rem] items-center border-b-2 transition-colors ${path === href ? 'border-ember' : 'border-transparent text-soft hover:text-ink'}`}>{label}</Link>
          ))}
        </nav>
        <button className="link min-h-[2.75rem] text-soft" onClick={() => { auth.clear(); router.push('/'); }}>Sign out</button>
      </header>
      {children}
    </div>
  );
}
