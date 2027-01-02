import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import LibraryList from "@/components/sector/LibraryList";
import Landscape from "@/components/sector/Landscape";
import CatalystList from "@/components/catalysts/CatalystList";
import { fetchCatalysts, upcoming } from "@/lib/catalysts";
import { landscapeFor } from "@/lib/landscapes";
import Subscribe from "@/components/Subscribe";
import TokenizedEquitiesHub from "@/components/tokenized/Hub";
import CharterTracker from "@/components/charters/Tracker";
import { tokenizedProfileHref } from "@/lib/tokenizedEquities";
import { sectorProfileHref, sectorProfiles } from "@/lib/sectorProfiles";
import { categories, type Category } from "@/lib/categories";
import { LIBRARY_SECTIONS, fetchLibrary } from "@/lib/library";
import { contentFor } from "@/lib/sectors/content";
import { sectorResearch } from "@/lib/sectors/research";
import { profileHref } from "@/lib/profiles";
import { metaDescription, nameList } from "@/lib/seo";
import {
  chartTitles,
  COMPANIES_VIEW,
  DIRECTORY_VIEW,
  LANDSCAPE_VIEW,
  BANK_CHARTERS_VIEW,
  CALENDAR_VIEW,
  MEDIA_VIEW,
  SECTOR_SECTIONS,
  chartHref,
  dashboardViews,
  sectorViews,
  type SectorView,
} from "@/lib/sectors/views";
import type { LibraryItem } from "@/lib/library";
import { dashboardPages } from "../../_sectors/registry";

export const revalidate = 3600;
export const dynamicParams = false;

export function generateStaticParams() {
  return categories.flatMap((c) => sectorViews(c.slug).map((v) => ({ category: c.slug, view: v.id })));
}

type Params = { params: Promise<{ category: string; view: string }> };

function describe({ slug, name, summary }: Category, v: SectorView): string {
  if (v.description) return metaDescription(v.description);
  if (v.id === COMPANIES_VIEW.id) {
    const content = contentFor(slug);
    if (!content) return summary;
    const who = content.directoryLabel?.toLowerCase() ?? "companies";
    return metaDescription(`${name}: the main ${who}, layer by layer, covering ${nameList(content.valueChain.map((l) => l.layer))}.`);
  }
  if (v.id === LANDSCAPE_VIEW.id) return metaDescription(`${name}: who is building the sector, the main companies grouped by what they do.`);
  if (v.id === MEDIA_VIEW.id) {
    return `${name}: the latest podcasts, news, newsletters and institutional reports, with short summaries and links to the originals.`;
  }
  const parts = v.id === DIRECTORY_VIEW.id ? dashboardViews(slug) : (SECTOR_SECTIONS[slug] ?? []);
  return parts.length > 0 ? metaDescription(`${summary} Dashboards: ${nameList(parts.map((p) => p.name))}.`, 260) : summary;
}

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { category: slug, view } = await params;
  const category = categories.find((c) => c.slug === slug);
  const v = sectorViews(slug).find((x) => x.id === view);
  if (!category || !v) return {};
  const name = v.id === COMPANIES_VIEW.id ? (contentFor(slug)?.directoryLabel ?? v.name) : v.name;
  return { title: `${category.name}: ${name} — Market Intelligence — Jacob Joseph`, description: describe(category, v) };
}

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const anchor = (text: string) => text.toLowerCase().replace(/[^a-z0-9]+/g, "-");

function Companies({ slug }: { slug: string }) {
  const content = contentFor(slug);
  if (!content) notFound();
  return (
    <>
      <p className="text-sm text-ink-2 leading-relaxed mb-8 max-w-2xl">
        The main {content.directoryLabel ? "institutions" : "companies"} at each layer, from the bottom of the{" "}
        {content.chainLabel ? "system" : "value chain"} to the top. Some appear at more than one layer.
      </p>
      {content.valueChain.map((layer) => (
        <div key={layer.layer} id={anchor(layer.layer)} className="mb-10 scroll-mt-32">
          <h2 className="text-2xl mb-1" style={serif}>
            {layer.layer}
          </h2>
          <p className="text-sm text-ink-3 mb-4">{layer.text}</p>
          <ul className="divide-y divide-line border-y border-line">
            {layer.companies.map((co) => {
              const href = sectorProfileHref(slug, co.name) ?? (slug === "tokenization" ? tokenizedProfileHref(co.name) : undefined) ?? profileHref(co.name, co.ticker);
              return (
              <li key={co.name} className="py-3 flex flex-col sm:flex-row sm:items-baseline gap-x-4 gap-y-0.5">
                <span className="sm:w-52 shrink-0 text-sm font-medium text-ink">
                  {href ? (
                    <Link href={href} className="text-accent hover:underline underline-offset-4">
                      {co.name} →
                    </Link>
                  ) : (
                    co.name
                  )}
                  {co.ticker && <span className="ml-2 text-xs font-normal text-ink-4 tabular-nums">{co.ticker}</span>}
                </span>
                <span className="text-sm text-ink-2">{co.note}</span>
              </li>
              );
            })}
          </ul>
          {layer.charts && layer.charts.length > 0 && (
            <p className="text-sm mt-3 flex flex-wrap gap-x-4 gap-y-1">
              {layer.charts.map((ch) =>
                ch.href ? (
                  <Link key={ch.label} href={ch.href} className="text-accent hover:underline underline-offset-4">
                    {ch.label} →
                  </Link>
                ) : null,
              )}
            </p>
          )}
        </div>
      ))}
      {sectorProfiles(slug).length > 0 && (
        <div className="mb-10">
          <h2 className="text-2xl mb-1" style={serif}>
            All company profiles
          </h2>
          <p className="text-sm text-ink-3 mb-4">
            What each company does in this sector, with products, deals, adoption, a SWOT and sources.
            {slug === "tokenization" && (
              <>
                {" "}
                Fifty more are profiled under{" "}
                <Link href="/dashboards/tokenization/tokenized-equities" className="text-accent hover:underline">
                  Tokenized Equities
                </Link>
                .
              </>
            )}
          </p>
          <ul className="grid gap-px bg-line border border-line sm:grid-cols-2">
            {sectorProfiles(slug).map((p) => (
              <li key={p.slug} className="bg-bg">
                <Link href={`/dashboards/${slug}/companies/${p.slug}`} className="block p-4 hover:bg-surface">
                  <span className="text-[11px] uppercase tracking-[0.12em] text-ink-4">{p.group}</span>
                  <span className="block text-sm font-medium text-ink">{p.name}{p.ticker && <span className="ml-2 text-xs font-normal text-ink-4">{p.ticker}</span>}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
      <p className="text-xs text-ink-4">
        Companies with an arrow have a full profile. More profiles are added as their investor presentations are read.
      </p>
    </>
  );
}

function Directory({ slug }: { slug: string }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {dashboardViews(slug).map((v) => (
        <div key={v.id} className="card p-5 flex flex-col">
          <Link href={`/dashboards/${slug}/${v.id}`} className="group">
            <h2 className="text-xl mb-1 group-hover:text-accent transition-colors" style={serif}>
              {v.name} →
            </h2>
          </Link>
          {v.description && <p className="text-sm text-ink-2 leading-relaxed mb-3">{v.description}</p>}
          <ul className="space-y-1 text-sm mt-auto">
            {chartTitles(slug, v.id).map((title) => (
              <li key={title}>
                <Link href={chartHref(slug, title)} className="text-accent hover:underline underline-offset-4">
                  {title}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

const byDate = (a: LibraryItem, b: LibraryItem) => (b.published_at ?? "").localeCompare(a.published_at ?? "");

async function Media({ slug, name }: { slug: string; name: string }) {
  const [library, research] = [await fetchLibrary(slug, 12, 60), sectorResearch(slug)];
  // Sources that cover the sector, newest first; then, apart, items from other
  // sources that were only tagged with the sector for something they discussed.
  const sections = LIBRARY_SECTIONS.map((s) => {
    const ofKind = library.filter((i) => i.kind === s.kind);
    return {
      ...s,
      items: ofKind.filter((i) => i.source_match).sort(byDate),
      also: ofKind.filter((i) => !i.source_match).sort(byDate).slice(0, 4),
    };
  }).filter((s) => s.items.length + s.also.length > 0);
  return (
    <>
      <p className="text-sm text-ink-2 leading-relaxed mb-10 max-w-2xl">
        What the research agents are reading on {name}: the latest podcasts, news, newsletters and institutional reports
        from the research list, newest first. Tap a podcast, post or report for a summary of up to five points, then follow
        the link to the original. News links go straight to the publisher.
      </p>

      {research.length > 0 && (
        <div className="mb-10">
          <h2 className="text-2xl mb-4" style={serif}>
            Research by Jacob
          </h2>
          <ul className="divide-y divide-line border-y border-line">
            {research.map((r) => (
              <li key={r.href} className="py-3">
                <Link href={r.href} className="text-sm text-ink hover:text-accent">
                  {r.title}
                </Link>
                <p className="text-xs text-ink-3 mt-0.5">{r.date}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {sections.map((s) => (
        <div key={s.kind} className="mb-10">
          <h2 className="text-2xl mb-1" style={serif}>
            {s.title}
          </h2>
          <p className="text-sm text-ink-3 mb-4">{s.blurb}</p>
          {s.items.length > 0 && <LibraryList items={s.items} />}
          {s.also.length > 0 && (
            <>
              <p className="text-xs font-medium uppercase tracking-wide text-ink-3 mt-6 mb-2">
                Also discussed {name} · from other sources
              </p>
              <LibraryList items={s.also} />
            </>
          )}
        </div>
      ))}

      {sections.length === 0 && (
        <p className="border border-dashed border-line px-8 py-12 text-center text-sm text-ink-3 mb-10">
          Nothing from the last 60 days yet. Podcasts, news and newsletters on {name} will appear here as the agents
          read them.
        </p>
      )}

      <Subscribe />
    </>
  );
}

async function SectorCalendar({ slug, name }: { slug: string; name: string }) {
  const events = upcoming(await fetchCatalysts(), slug);
  return (
    <>
      <p className="text-sm text-ink-2 leading-relaxed max-w-2xl mb-8">
        Confirmed dates that can move {name}, each linked to the official page that announced it. Unannounced dates are left
        out rather than estimated. <a href="/calendar" className="text-accent hover:underline">Full catalyst calendar →</a>
      </p>
      {events.length ? (
        <CatalystList events={events} showSectors={false} />
      ) : (
        <p className="border border-dashed border-line px-8 py-12 text-center text-sm text-ink-3 mb-10">
          No confirmed {name} dates yet. They appear here as companies and regulators announce them.
        </p>
      )}
    </>
  );
}

export default async function SectorViewPage({ params }: Params) {
  const { category: slug, view } = await params;
  const category = categories.find((c) => c.slug === slug);
  if (!category) notFound();
  if (view === LANDSCAPE_VIEW.id) {
    const data = landscapeFor(slug);
    if (!data) notFound();
    return <Landscape data={data} sectorName={category.name} slug={slug} />;
  }
  if (slug === "tokenization" && view === "tokenized-equities") return <TokenizedEquitiesHub />;
  if (view === BANK_CHARTERS_VIEW.id) return <CharterTracker slug={slug} />;
  if (view === CALENDAR_VIEW.id) return <SectorCalendar slug={slug} name={category.name} />;
  if (view === COMPANIES_VIEW.id) return <Companies slug={slug} />;
  if (view === MEDIA_VIEW.id) return <Media slug={slug} name={category.name} />;
  if (view === DIRECTORY_VIEW.id) return <Directory slug={slug} />;
  const Page = dashboardPages[slug]?.[view];
  if (!Page) notFound();
  return <Page />;
}
