"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Sohbet" },
  { href: "/plan", label: "Gezi planı" },
  { href: "/about", label: "Hakkında" },
];

export function Header() {
  const pathname = usePathname();
  return (
    <header className="site-header">
      <Link href="/" className="brand">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/logo.png" alt="" width={38} height={38} />
        <span>
          <strong>Seyyah</strong>
          <small>Türkiye seyahat asistanı</small>
        </span>
      </Link>
      <nav className="nav" aria-label="Ana menü">
        {LINKS.map((l) => (
          <Link key={l.href} href={l.href} aria-current={pathname === l.href ? "page" : undefined}>
            {l.label}
          </Link>
        ))}
      </nav>
    </header>
  );
}
