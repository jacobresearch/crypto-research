"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { categories } from "@/lib/categories";

const items = [
  { href: "/dashboards", label: "Overview" },
  ...categories.map((c) => ({ href: `/dashboards/${c.slug}`, label: c.name })),
];

export default function CategorySidebar() {
  const pathname = usePathname();
  return (
    <nav aria-label="Market Intelligence categories" className="lg:sticky lg:top-36">
      <p className="hidden lg:block text-xs font-medium uppercase tracking-wide text-ink-3 mb-3 pl-4">
        Market Intelligence
      </p>
      <ul className="flex flex-wrap gap-2 lg:block lg:border-l lg:border-line text-sm">
        {items.map(({ href, label }) => {
          const active =
            pathname === href || (href !== "/dashboards" && pathname.startsWith(`${href}/`));
          return (
            <li key={href}>
              <Link
                href={href}
                aria-current={active ? "page" : undefined}
                className={`block border px-3 py-1.5 transition-colors lg:border-0 lg:border-l-2 lg:-ml-px lg:px-4 lg:py-2 ${
                  active
                    ? "border-accent text-ink font-medium"
                    : "border-line text-ink-2 hover:text-ink lg:border-transparent"
                }`}
              >
                {label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
