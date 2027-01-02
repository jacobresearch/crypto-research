"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import ThemeToggle from "./ThemeToggle";

const links = [
  { href: "/dashboards", label: "Market Intelligence" },
  { href: "/terminal", label: "Terminal" },
  { href: "/calendar", label: "Calendar" },
  { href: "/research", label: "Research" },
  { href: "/reports", label: "Reports" },
  { href: "/media", label: "Media" },
  { href: "/about", label: "About" },
];

const briefingLink = { href: "/briefing", label: "Daily Briefing" };

export default function Nav({ showBriefing }: { showBriefing: boolean }) {
  const pathname = usePathname();
  return (
    <nav className="px-6 lg:px-8 py-5 flex flex-wrap items-center justify-between gap-x-10 gap-y-3">
      <Link
        href="/"
        className="text-sm font-medium tracking-wide text-ink"
      >
        Jacob Joseph
      </Link>
      <div className="flex items-center gap-x-6 sm:gap-x-8 gap-y-2 flex-wrap text-sm">
        {(showBriefing ? [briefingLink, ...links] : links).map(({ href, label }) => {
          const active = pathname === href || pathname.startsWith(`${href}/`);
          return (
            <Link
              key={href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={`nav-link transition-colors ${
                active ? "text-ink font-medium" : "text-ink-2 hover:text-ink"
              }`}
            >
              {label}
            </Link>
          );
        })}
        <ThemeToggle />
      </div>
    </nav>
  );
}
