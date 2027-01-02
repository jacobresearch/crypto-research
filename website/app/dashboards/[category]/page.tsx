import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import LegacyAnchorRedirect from "@/components/sector/LegacyAnchorRedirect";
import LibraryList from "@/components/sector/LibraryList";
import { categories } from "@/lib/categories";
import { fetchLibrary } from "@/lib/library";
import { sectorIndicators as energyIndicators } from "@/lib/energy";
import { spaceIndicators } from "@/lib/space";
import { fetchOverviewSignals, narratives } from "@/lib/overview";
import { contentFor } from "@/lib/sectors/content";
import type { SectorLink } from "@/lib/sectors/types";
import { dashboardViews } from "@/lib/sectors/views";
import { sectorMarket } from "@/lib/sectorProfiles";

export const revalidate = 3600;
export const dynamicParams = false;

export function generateStaticParams() {
  return categories.map((c) => ({ category: c.slug }));
}

type Params = { params: Promise<{ category: string }> };

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { category: slug } = await params;
  const category = categories.find((c) => c.slug === slug);
  return category
    ? { title: `${category.name} — Market Intelligence — Jacob Joseph`, description: category.summary }
    : {};
}

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

function Links({ links }: { links: SectorLink[] }) {
  return (
    <ul className="space-y-1.5 text-sm">
      {links.map((l) => (
        <li key={l.label}>
          {l.href ? (
            <Link href={l.href} className="text-accent hover:underline underline-offset-4">
              {l.label} →
            </Link>
          ) : (
            <span className="text-ink-3">{l.label}</span>
          )}
        </li>
      ))}
    </ul>
  );
}

function Heading({ children, sub }: { children: React.ReactNode; sub?: string }) {
  return (
    <>
      <h2 className={`text-2xl ${sub ? "mb-1" : "mb-4"}`} style={serif}>
        {children}
      </h2>
      {sub && <p className="text-sm text-ink-3 mb-4">{sub}</p>}
    </>
  );
}

export default async function SectorOverviewPage({ params }: Params) {
  const { category: slug } = await params;
  const category = categories.find((c) => c.slug === slug);
  const content = contentFor(slug);
  if (!category || !content) notFound();

  const [signals, library] = await Promise.all([fetchOverviewSignals(), fetchLibrary(slug, 8, 30)]);
  const mine = signals.filter((s) => s.sectors.includes(slug));
  if (slug === "space-economy") mine.push(...spaceIndicators);
  if (slug === "energy") mine.push(...energyIndicators);
  const related = narratives.filter((n) => n.dashboards.some((d) => d.href === `/dashboards/${slug}`));
  const views = dashboardViews(slug);
  const newest = (items: typeof library) =>
    items.filter((i) => i.source_match).sort((a, b) => (b.published_at ?? "").localeCompare(a.published_at ?? ""));
  const latest = [
    ...newest(library.filter((i) => i.kind === "podcast_episode")).slice(0, 3),
    ...newest(library.filter((i) => i.kind !== "podcast_episode")).slice(0, 3),
  ];

  return (
    <>
      <LegacyAnchorRedirect slug={slug} />

      {/* EXPLAINER */}
      <div className="grid gap-4 md:grid-cols-3 mb-12">
        {content.explainer.map((e) => (
          <div key={e.heading} className="card p-5">
            <h2 className="text-xs font-medium uppercase tracking-wide text-accent mb-2">{e.heading}</h2>
            <p className="text-sm text-ink-2 leading-relaxed">{e.text}</p>
          </div>
        ))}
      </div>

      {/* MARKET SIZE */}
      {sectorMarket(slug) && (
        <div className="mb-12">
          <Heading sub={sectorMarket(slug)!.intro}>Market size</Heading>
          <div className="grid gap-3 grid-cols-2 lg:grid-cols-4 mb-4">
            {sectorMarket(slug)!.figures.map((f) => (
              <a key={f.label} href={f.url} target="_blank" rel="noopener noreferrer" className="card card-hover p-5">
                <p className="text-xs text-ink-3 mb-1">{f.label}</p>
                <p className="text-3xl tabular-nums mb-1" style={serif}>
                  {f.value}
                </p>
                <p className="text-xs text-ink-3">
                  {f.note} · {f.publisher}
                </p>
              </a>
            ))}
          </div>
          {sectorMarket(slug)!.outlook.length > 0 && (
            <div className="card p-5">
              <p className="text-xs font-medium uppercase tracking-wide text-accent mb-2">Where forecasters see it going</p>
              <ul className="space-y-1.5 text-sm text-ink-2">
                {sectorMarket(slug)!.outlook.map((o) => (
                  <li key={o.url + o.text}>
                    {o.text}{" "}
                    <a href={o.url} target="_blank" rel="noopener noreferrer" className="text-[11px] text-ink-4 hover:text-accent">
                      [{o.publisher}]
                    </a>
                  </li>
                ))}
              </ul>
              <p className="text-xs text-ink-4 mt-3">Forecasts are the named firms&apos; views, not Jacob Joseph&apos;s.</p>
            </div>
          )}
        </div>
      )}

      {/* KEY INDICATORS */}
      {mine.length > 0 && (
        <div className="mb-12">
          <Heading>Key indicators</Heading>
          <div className="grid gap-3 sm:grid-cols-2">
            {mine.map((s) => (
              <Link key={s.label} href={s.href} className="card card-hover group flex flex-col p-5">
                <p className="text-sm text-ink-2 mb-1">{s.label}</p>
                <p className={`text-3xl tabular-nums mb-2 ${s.value.startsWith("−") ? "text-neg" : ""}`} style={serif}>
                  {s.value}
                </p>
                <p className="text-xs text-ink-3">{s.context}</p>
                <p className="text-xs text-ink-4 mt-auto pt-3 flex justify-between">
                  <span>{s.period}</span>
                  <span className="group-hover:text-accent">Chart →</span>
                </p>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* VALUE CHAIN */}
      <div className="mb-12">
        <Heading sub={content.chainLabel ? undefined : "From the bottom of the stack to the top. Tap a company list for the full directory."}>
          {content.chainLabel ?? "Value chain"}
        </Heading>
        <ol className="space-y-3">
          {content.valueChain.map((layer, i) => (
            <li key={layer.layer} className="card p-5">
              <div className="flex items-baseline gap-3 mb-1">
                <span className="text-xs tabular-nums text-ink-4">{String(i + 1).padStart(2, "0")}</span>
                <h3 className="text-lg" style={serif}>
                  {layer.layer}
                </h3>
              </div>
              <p className="text-sm text-ink-2 leading-relaxed mb-3">{layer.text}</p>
              <Link href={`/dashboards/${slug}/companies#${layer.layer.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`} className="flex flex-wrap gap-1.5 mb-1">
                {layer.companies.map((co) => (
                  <span key={co.name} className="rounded-full border border-line px-2.5 py-0.5 text-xs text-ink-2 hover:border-ink-4">
                    {co.name}
                  </span>
                ))}
              </Link>
              {layer.charts && layer.charts.length > 0 && (
                <div className="mt-3">
                  <Links links={layer.charts} />
                </div>
              )}
            </li>
          ))}
        </ol>
      </div>

      {/* SUPPLY AND DEMAND */}
      {content.supply && content.demand && (
        <div className="mb-12">
          <Heading sub="Where the two meet shows pricing power, shortages and spare capacity.">Supply and demand</Heading>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="card p-5">
              <h3 className="text-xs font-medium uppercase tracking-wide text-accent mb-3">Supply</h3>
              <Links links={content.supply} />
            </div>
            <div className="card p-5">
              <h3 className="text-xs font-medium uppercase tracking-wide text-accent mb-3">Demand</h3>
              <Links links={content.demand} />
            </div>
          </div>
        </div>
      )}

      {/* NARRATIVES AND WATCH */}
      <div className="grid gap-4 md:grid-cols-2 mb-12">
        {related.map((n) => (
          <div key={n.title} className="card p-5">
            <p className="text-xs font-medium uppercase tracking-wide text-accent mb-2">Narrative</p>
            <h3 className="text-lg mb-2" style={serif}>
              {n.title}
            </h3>
            <p className="text-sm text-ink-2 leading-relaxed mb-3">{n.thesis}</p>
            <Links links={n.charts.map((ch) => ({ label: ch.title, href: ch.href }))} />
          </div>
        ))}
        <div className="card p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-accent mb-2">What to watch</p>
          <ul className="list-disc pl-5 space-y-2 text-sm text-ink-2 leading-relaxed">
            {content.watch.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* DASHBOARDS */}
      {views.length > 1 && (
        <div className="mb-12">
          <Heading>Dashboards</Heading>
          <div className="grid gap-3 sm:grid-cols-2">
            {views.map((v) => (
              <Link key={v.id} href={`/dashboards/${slug}/${v.id}`} className="card card-hover px-5 py-4 text-sm flex justify-between">
                <span>{v.name}</span>
                <span className="text-ink-4">→</span>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* LATEST */}
      {latest.length > 0 && (
        <div className="mb-4">
          <div className="flex items-end justify-between gap-4 mb-4">
            <Heading>Latest reading</Heading>
            <Link href={`/dashboards/${slug}/media`} className="text-sm text-accent hover:underline shrink-0 mb-4">
              All research &amp; media →
            </Link>
          </div>
          <LibraryList items={latest} />
        </div>
      )}
    </>
  );
}
