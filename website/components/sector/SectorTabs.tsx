"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { CALENDAR_VIEW, COMPANIES_VIEW, DIRECTORY_VIEW, LANDSCAPE_VIEW, MEDIA_VIEW, featureViews, hasLandscape, SECTOR_SECTIONS, dashboardViews, dashboardsHref } from "@/lib/sectors/views";

const pillClass = (active: boolean) =>
  `shrink-0 whitespace-nowrap rounded-full border px-3 py-1 text-xs transition-colors ${
    active ? "border-accent text-ink font-medium" : "border-line text-ink-2 hover:text-ink hover:border-ink-4"
  }`;

const tabClass = (active: boolean) =>
  `shrink-0 whitespace-nowrap border-b-2 px-1 pb-2 text-sm transition-colors ${
    active ? "border-accent text-ink font-medium" : "border-transparent text-ink-3 hover:text-ink"
  }`;

// The sector's tabs: Overview, Landscape, Calendar, Dashboards, Companies, Research & Media. Under
// Dashboards, a second row: the pages a sector's dashboards are split into (AI), or
// the sections of a single dashboards page, linked by anchor.
export default function SectorTabs({ slug, directoryLabel }: { slug: string; directoryLabel: string }) {
  const pathname = usePathname();
  const base = `/dashboards/${slug}`;
  const views = dashboardViews(slug);
  const current = pathname.slice(base.length + 1).split("/")[0] ?? "";
  const onDashboard = current === DIRECTORY_VIEW.id || views.some((v) => v.id === current);
  const dashHref = dashboardsHref(slug);
  const [hash, setHash] = useState("");
  useEffect(() => {
    const read = () => setHash(window.location.hash.slice(1));
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, [pathname]);
  const single = views.length === 1 ? views[0] : null;
  const sections = single ? (SECTOR_SECTIONS[slug] ?? []) : [];

  return (
    <nav aria-label="Sector" className="mb-10">
      <div className="flex gap-6 overflow-x-auto [scrollbar-width:none] border-b border-line">
        <Link href={base} className={tabClass(current === "")} aria-current={current === "" ? "page" : undefined}>
          Overview
        </Link>
        {featureViews(slug).map((v) => (
          <Link key={v.id} href={`${base}/${v.id}`} className={tabClass(current === v.id)} aria-current={current === v.id ? "page" : undefined}>
            {v.name}
          </Link>
        ))}
        {hasLandscape(slug) && (
          <Link
            href={`${base}/${LANDSCAPE_VIEW.id}`}
            className={tabClass(current === LANDSCAPE_VIEW.id)}
            aria-current={current === LANDSCAPE_VIEW.id ? "page" : undefined}
          >
            {LANDSCAPE_VIEW.name}
          </Link>
        )}
        <Link
          href={`${base}/${CALENDAR_VIEW.id}`}
          className={tabClass(current === CALENDAR_VIEW.id)}
          aria-current={current === CALENDAR_VIEW.id ? "page" : undefined}
        >
          {CALENDAR_VIEW.name}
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
      {onDashboard && single && (
        <div className="flex gap-2 pt-4 overflow-x-auto [scrollbar-width:none] lg:flex-wrap lg:overflow-visible">
          <Link href={`${base}/${single.id}`} onClick={() => setHash("")} className={pillClass(!sections.some((x) => x.id === hash))}>
            {DIRECTORY_VIEW.name}
          </Link>
          {sections.map((x) => (
            <Link key={x.id} href={`${base}/${single.id}#${x.id}`} onClick={() => setHash(x.id)} className={pillClass(hash === x.id)}>
              {x.name}
            </Link>
          ))}
        </div>
      )}
      {onDashboard && views.length > 1 && (
        <div className={`flex gap-2 pt-4 ${views.length <= 3 ? "flex-wrap" : "overflow-x-auto [scrollbar-width:none] lg:flex-wrap lg:overflow-visible"}`}>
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
