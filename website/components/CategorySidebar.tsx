"use client";
import { useEffect, useRef } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { categories } from "@/lib/categories";
import { contentFor } from "@/lib/sectors/content";
import { COMPANIES_VIEW, sectorViews } from "@/lib/sectors/views";

const items = [
  { href: "/dashboards", label: "Overview", sections: [] },
  ...categories.map((c) => ({
    href: `/dashboards/${c.slug}`,
    label: c.name,
    sections: [
      { id: "", name: "Overview" },
      ...sectorViews(c.slug).filter((v) => v.id !== "dashboards").map((v) => ({
        id: v.id,
        name: v.id === COMPANIES_VIEW.id ? (contentFor(c.slug)?.directoryLabel ?? v.name) : v.name,
      })),
    ],
  })),
];

// Left column on large screens, a single swipeable row on small ones.
export default function CategorySidebar() {
  const pathname = usePathname();
  const listRef = useRef<HTMLUListElement>(null);

  // On small screens, bring the current category into view within the row.
  useEffect(() => {
    const list = listRef.current;
    const current = list?.querySelector<HTMLElement>('[aria-current="page"]');
    if (!list || !current) return;
    const offset = current.getBoundingClientRect().left - list.getBoundingClientRect().left;
    list.scrollLeft += offset - 24;
  }, [pathname]);

  return (
    <nav aria-label="Market Intelligence" className="lg:sticky lg:top-20 lg:py-10 lg:pl-8 lg:pr-4">
      <p className="hidden lg:block text-xs font-medium uppercase tracking-wide text-ink-3 mb-3 pl-4">
        Market Intelligence
      </p>
      <ul
        ref={listRef}
        className="flex gap-2 overflow-x-auto [scrollbar-width:none] px-6 py-3 text-sm lg:block lg:overflow-visible lg:border-l lg:border-line lg:p-0"
      >
        {items.map(({ href, label, sections }) => {
          const active =
            pathname === href || (href !== "/dashboards" && pathname.startsWith(`${href}/`));
          return (
            <li key={href} className="shrink-0">
              <Link
                href={href}
                aria-current={active ? "page" : undefined}
                className={`block whitespace-nowrap border px-3 py-1.5 transition-colors lg:border-0 lg:border-l-2 lg:-ml-px lg:px-4 lg:py-2 ${
                  active
                    ? "border-accent text-ink font-medium"
                    : "border-line text-ink-2 hover:text-ink lg:border-transparent"
                }`}
              >
                {label}
              </Link>
              {active && sections.length > 0 && (
                <ul className="hidden lg:block pb-2">
                  {sections.map((section) => {
                    const sectionHref = section.id ? `${href}/${section.id}` : href;
                    return (
                    <li key={section.id}>
                      <Link
                        href={sectionHref}
                        aria-current={pathname === sectionHref ? "page" : undefined}
                        className={`block py-1 pl-8 pr-4 transition-colors ${pathname === sectionHref ? "text-ink font-medium" : "text-ink-3 hover:text-ink"}`}
                      >
                        {section.name}
                      </Link>
                    </li>
                    );
                  })}
                </ul>
              )}
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
