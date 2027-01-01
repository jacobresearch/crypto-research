"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { COMPANIES_VIEW, DIRECTORY_VIEW, MEDIA_VIEW, dashboardViews, dashboardsHref } from "@/lib/sectors/views";

const tabClass = (active: boolean) =>
  `shrink-0 whitespace-nowrap border-b-2 px-1 pb-2 text-sm transition-colors ${
    active ? "border-accent text-ink font-medium" : "border-transparent text-ink-3 hover:text-ink"
  }`;

// The sector's tabs: Overview, Dashboards, Companies, Research & Media. Where a
// sector's dashboards are split into pages (AI), a second row lists them.
export default function SectorTabs({ slug, directoryLabel }: { slug: string; directoryLabel: string }) {
  const pathname = usePathname();
  const base = `/dashboards/${slug}`;
  const views = dashboardViews(slug);
  const current = pathname.slice(base.length + 1).split("/")[0] ?? "";
  const onDashboard = current === DIRECTORY_VIEW.id || views.some((v) => v.id === current);
  const dashHref = dashboardsHref(slug);

  return (
    <nav aria-label="Sector" className="mb-10">
      <div className="flex gap-6 overflow-x-auto [scrollbar-width:none] border-b border-line">
        <Link href={base} className={tabClass(current === "")} aria-current={current === "" ? "page" : undefined}>
          Overview
        </Link>
        {dashHref ? (
          <Link href={dashHref} className={tabClass(onDashboard)} aria-current={onDashboard ? "page" : undefined}>
            Dashboards
          </Link>
        ) : (
          <span className="shrink-0 whitespace-nowrap px-1 pb-2 text-sm text-ink-4" title="In development">
            Dashboards · soon
          </span>
        )}
        <Link
          href={`${base}/${COMPANIES_VIEW.id}`}
          className={tabClass(current === COMPANIES_VIEW.id)}
          aria-current={current === COMPANIES_VIEW.id ? "page" : undefined}
        >
          {directoryLabel}
        </Link>
        <Link
          href={`${base}/${MEDIA_VIEW.id}`}
          className={tabClass(current === MEDIA_VIEW.id)}
          aria-current={current === MEDIA_VIEW.id ? "page" : undefined}
        >
          {MEDIA_VIEW.name}
        </Link>
      </div>
      {onDashboard && views.length > 1 && (
        <div className="flex gap-2 overflow-x-auto [scrollbar-width:none] pt-4 lg:flex-wrap lg:overflow-visible">
          {[DIRECTORY_VIEW, ...views].map((v) => (
            <Link
              key={v.id}
              href={`${base}/${v.id}`}
              aria-current={current === v.id ? "page" : undefined}
              className={`shrink-0 whitespace-nowrap rounded-full border px-3 py-1 text-xs transition-colors ${
                current === v.id ? "border-accent text-ink font-medium" : "border-line text-ink-2 hover:text-ink hover:border-ink-4"
              }`}
            >
              {v.name}
            </Link>
          ))}
        </div>
      )}
    </nav>
  );
}
