import type { Metadata } from "next";
import Link from "next/link";
import LibraryList from "@/components/sector/LibraryList";
import { briefings } from "@/lib/briefings";
import { MEDIA_GROUPS, searchMedia, searchSite, searchWords, type Hit } from "@/lib/terminal/search";

export const metadata: Metadata = {
  title: "Terminal — Jacob Joseph",
  description:
    "Search the daily briefings, charts, dashboards, company profiles, research, podcasts, reports and news behind Jacob Joseph's market intelligence.",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const EXAMPLES = ["NVIDIA", "stablecoin supply", "humanoid", "bitcoin mining", "hyperscaler capex", "nuclear", "tokenised treasuries", "Helium"];
const SITE_GROUPS: { kind: Hit["kind"]; title: string }[] = [
  { kind: "briefing", title: "Daily briefings" },
  { kind: "chart", title: "Charts" },
  { kind: "dashboard", title: "Dashboards" },
  { kind: "company", title: "Companies" },
  { kind: "research", title: "Research and reports" },
];

type Props = { searchParams: Promise<{ q?: string | string[] }> };

function SiteResults({ hits }: { hits: Hit[] }) {
  return (
    <ul className="divide-y divide-line border-y border-line">
      {hits.map((h) => (
        <li key={`${h.kind}-${h.href}-${h.title}`} className="py-2.5">
          <Link href={h.href} className="text-sm text-ink hover:text-accent">
            {h.title} →
          </Link>
          <p className="text-xs text-ink-3 mt-0.5 line-clamp-2">{h.context}</p>
        </li>
      ))}
    </ul>
  );
}

export default async function TerminalPage({ searchParams }: Props) {
  const raw = (await searchParams).q;
  const q = (Array.isArray(raw) ? raw[0] : raw ?? "").slice(0, 120).trim();
  const words = searchWords(q);
  const [site, media] = await Promise.all([
    Promise.resolve(words.length ? searchSite(words) : null),
    searchMedia(words),
  ]);
  const latest = briefings()[0];
  const siteCount = site ? Object.values(site).reduce((n, l) => n + l.length, 0) : 0;
  const mediaCount = Object.values(media).reduce((n, l) => n + l.length, 0);

  return (
    <section className="mx-auto max-w-5xl px-5 sm:px-8 py-12 sm:py-16">
      <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-ink-3 mb-2">Terminal</p>
      <h1 className="text-4xl sm:text-5xl mb-3" style={serif}>
        Search the research
      </h1>
      <p className="text-sm text-ink-2 leading-relaxed max-w-2xl mb-6">
        One search across the daily briefings, dashboards, company profiles, research and everything the research agents read: podcasts,
        reports, articles and news. Results come from what is already published here, with a link to each chart or
        original. Nothing is written by AI on the spot.
      </p>

      <form action="/terminal" method="get" role="search" className="flex gap-2 mb-3">
        <label htmlFor="q" className="sr-only">
          Search
        </label>
        <input
          id="q"
          name="q"
          type="search"
          defaultValue={q}
          maxLength={120}
          placeholder="Try a company, a sector or a question, such as stablecoin supply"
          className="flex-1 min-w-0 rounded-lg border border-line bg-surface px-4 py-3 text-base text-ink placeholder:text-ink-4 focus:outline-none focus:border-accent"
        />
        <button type="submit" className="rounded-lg bg-accent px-5 py-3 text-sm font-medium text-white hover:opacity-90">
          Search
        </button>
      </form>
      <div className="flex flex-wrap gap-2 mb-12">
        {EXAMPLES.map((e) => (
          <Link key={e} href={`/terminal?q=${encodeURIComponent(e)}`}
            className="rounded-full border border-line px-3 py-1 text-xs text-ink-2 hover:text-ink hover:border-ink-4">
            {e}
          </Link>
        ))}
      </div>

      {site && (
        <section className="mb-14" aria-live="polite">
          <h2 className="text-2xl mb-1" style={serif}>
            From our dashboards and research
          </h2>
          <p className="text-sm text-ink-3 mb-6">
            {siteCount
              ? `${siteCount} matches for “${q}”.`
              : `Nothing on the site matches “${q}”. Try fewer or broader words, or a company or sector name.`}
          </p>
          <div className="grid gap-x-8 gap-y-10 md:grid-cols-2">
            {SITE_GROUPS.filter((g) => site[g.kind].length).map((g) => (
              <div key={g.kind}>
                <h3 className="text-xs font-medium uppercase tracking-wide text-ink-3 mb-2">{g.title}</h3>
                <SiteResults hits={site[g.kind]} />
              </div>
            ))}
          </div>
        </section>
      )}

      {!words.length && latest && (
        <section className="mb-14">
          <h2 className="text-2xl mb-4" style={serif}>
            Latest daily briefing
          </h2>
          <Link href={`/briefing/${latest.slug}`} className="card block p-5 sm:p-6 hover:border-accent transition-colors">
            <p className="text-lg text-ink mb-1" style={serif}>
              {latest.title} →
            </p>
            <p className="text-sm text-ink-2 leading-relaxed">{latest.standfirst}</p>
          </Link>
          <p className="text-xs text-ink-3 mt-3">
            <Link href="/briefing" className="underline underline-offset-4 hover:text-accent">
              All daily briefings
            </Link>
          </p>
        </section>
      )}

      <section>
        <h2 className="text-2xl mb-1" style={serif}>
          {words.length ? "Podcasts, reports and news" : "Latest from the research agents"}
        </h2>
        <p className="text-sm text-ink-3 mb-8">
          {words.length
            ? mediaCount
              ? `What the agents read in the last six months that mentions “${q}”, newest first.`
              : `Nothing the agents read in the last six months mentions “${q}”.`
            : "The newest podcasts, reports, articles and news across every sector, from the last 30 days."}
        </p>
        {MEDIA_GROUPS.map((g) =>
          media[g.id]?.length ? (
            <div key={g.id} id={g.id} className="mb-12 scroll-mt-32">
              <h3 className="text-xl mb-1" style={serif}>
                {g.title}
              </h3>
              <p className="text-sm text-ink-3 mb-4">{g.blurb}</p>
              <LibraryList items={media[g.id]} />
            </div>
          ) : null,
        )}
        {!words.length && !mediaCount && (
          <p className="border border-dashed border-line px-8 py-12 text-center text-sm text-ink-3">
            The latest podcasts, reports and news are loading. Please check back shortly.
          </p>
        )}
      </section>
    </section>
  );
}
