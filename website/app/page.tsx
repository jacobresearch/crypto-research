import type { Metadata } from "next";
import Link from "next/link";
import {
  allReports,
  makeSlug,
  seriesMeta,
  protocolResearch,
  protocolAccent,
  keyFigure,
} from "./reports/data";
import { fetchOverviewSignals, type Signal } from "@/lib/overview";
import { sectorIndicators as energyIndicators } from "@/lib/energy";
import { spaceIndicators } from "@/lib/space";
import { briefings, longDate } from "@/lib/briefings";
import Reveal from "@/components/Reveal";
import CountUp from "@/components/CountUp";
import Subscribe from "@/components/Subscribe";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Jacob Joseph — Research Analyst",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

type LatestItem = {
  key: string;
  href: string;
  category: string;
  accent: string;
  title: string;
  summary: string;
  figure: string | null;
  figureLabel?: string;
  timestamp: number;
};

function getLatestItems(n = 6): LatestItem[] {
  const monthly: LatestItem[] = allReports().map((r) => {
    const slug = makeSlug(r.series, r.month, r.year);
    return {
      key: slug,
      href: `/reports/${slug}`,
      category: seriesMeta[r.series].label,
      accent: seriesMeta[r.series].accent,
      title: `${r.month} ${r.year}`,
      summary: r.insight,
      figure: keyFigure(r.insight),
      timestamp: new Date(`1 ${r.month} ${r.year}`).getTime(),
    };
  });

  const protocol: LatestItem[] = protocolResearch.map((r) => ({
    key: r.slug,
    href: `/reports/${r.slug}`,
    category: "Protocol Research",
    accent: protocolAccent,
    title: r.title,
    summary:
      r.description[0].length > 140
        ? `${r.description[0].slice(0, 140)}…`
        : r.description[0],
    figure: r.figure ?? null,
    figureLabel: r.figureLabel,
    timestamp: new Date(`1 ${r.date}`).getTime(),
  }));

  // Entries are appended oldest-first, so reversing before the (stable) sort
  // puts the newest-added first among items from the same month.
  return [...protocol.reverse(), ...monthly.reverse()]
    .sort((a, b) => b.timestamp - a.timestamp)
    .slice(0, n);
}

/** The headline signal of each sector, from the same list as the Market Intelligence overview. */
async function getSectorSignals(): Promise<Signal[]> {
  const all = [...(await fetchOverviewSignals()), ...energyIndicators.slice(0, 1), ...spaceIndicators.slice(0, 1)];
  const seen = new Set<string>();
  return all.filter((s) => (seen.has(s.theme) ? false : (seen.add(s.theme), true))).slice(0, 16);
}

// Headline numbers for the hero, as given by Jacob (update here when they change).
const STATS = [
  { label: "Reports", value: 100 },
  { label: "Press mentions", value: 50 },
  { label: "Narratives", value: 15 },
  { label: "Dashboards", value: 150 },
];

export default async function Home() {
  const latest = getLatestItems(6);
  const [briefing] = briefings();
  const cards = await getSectorSignals();

  return (
    <>
      {/* HERO */}
      <section
        className="hero-headlight relative overflow-hidden"
        style={{ color: "var(--hero-ink)" }}
      >
        {/* Light beams under a film grain, in the theme's palette (see globals.css). */}
        <div className="hero-glow" aria-hidden="true" />
        <div className="hero-beam" aria-hidden="true" />
        <div className="hero-beam hero-beam-2" aria-hidden="true" />
        <div className="hero-shade" aria-hidden="true" />
        <div className="hero-grain" aria-hidden="true" />
        <svg
          className="absolute inset-x-0 bottom-0 w-full h-40 opacity-20"
          viewBox="0 0 1200 160"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <path
            d="M0,120 C120,110 180,60 300,72 C420,84 470,130 600,104 C730,78 780,30 900,40 C1020,50 1080,96 1200,70"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            pathLength={1}
            className="sparkline-path"
          />
        </svg>
        <div className="relative max-w-5xl mx-auto px-6 pt-14 pb-16 sm:pt-20 sm:pb-20">
          <Reveal>
            <p
              className="text-xs uppercase tracking-[0.18em] mb-5"
              style={{ color: "var(--hero-ink-2)" }}
            >
              Research Analyst · Markets &amp; Emerging Technology
            </p>
            <h1 className="text-5xl sm:text-6xl mb-5 leading-[1.05]" style={serif}>
              Tracking Narratives.
            </h1>
            <p
              className="text-base sm:text-lg max-w-xl leading-relaxed mb-10"
              style={{ color: "var(--hero-ink-2)" }}
            >
              Data-driven research on the technologies, companies and economic forces reshaping
              markets, built on years of institutional research in digital assets.
            </p>
          </Reveal>

          <Reveal delay={150}>
            <dl className="grid grid-cols-2 sm:grid-cols-4 gap-6 max-w-2xl mb-10">
              {STATS.map((stat) => (
                <div key={stat.label}>
                  <dt className="text-xs mb-1" style={{ color: "var(--hero-ink-2)" }}>{stat.label}</dt>
                  <dd className="text-3xl sm:text-4xl" style={serif}>
                    <CountUp value={stat.value} suffix="+" />
                  </dd>
                </div>
              ))}
            </dl>

            <div className="flex flex-wrap gap-3">
              <Link
                href="/reports"
                className="inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-sm font-medium transition-transform hover:-translate-y-0.5"
                style={{ background: "var(--hero-ink)", color: "var(--hero-from)" }}
              >
                Read the research <span aria-hidden="true">→</span>
              </Link>
              <Link
                href="/dashboards"
                className="hero-outline inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-sm font-medium border transition-colors"
              >
                Market intelligence
              </Link>
            </div>
          </Reveal>
        </div>
      </section>

      {/* DAILY BRIEFING */}
      {briefing && (
        <section className="max-w-5xl mx-auto px-6 pt-16">
          <Reveal>
            <Link href="/briefing" className="card card-hover group block p-6">
              <p className="text-xs font-medium uppercase tracking-wide text-accent mb-3">
                Daily Briefing · {longDate(briefing.slug)}
              </p>
              <p className="text-xl leading-snug mb-3 group-hover:text-accent transition-colors" style={serif}>
                {briefing.standfirst || briefing.title}
              </p>
              <p className="text-sm text-accent">Read the briefing →</p>
            </Link>
          </Reveal>
        </section>
      )}

      {/* LIVE SIGNALS */}
      {cards.length > 0 && (
        <section className="max-w-5xl mx-auto px-6 pt-16 pb-4">
          <Reveal>
            <div className="flex items-end justify-between gap-4 mb-6">
              <div>
                <h2 className="text-2xl mb-1" style={serif}>
                  Live Signals
                </h2>
                <p className="text-sm text-ink-3">The latest headline figure from each sector, updated as new data arrives.</p>
              </div>
              <Link href="/dashboards" className="text-sm text-accent hover:underline shrink-0">
                All categories →
              </Link>
            </div>
          </Reveal>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {cards.map((c, i) => (
              <Reveal key={`${c.theme}-${c.label}`} delay={(i % 4) * 80}>
                <Link href={c.href} className="card card-hover block p-5 h-full">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-accent mb-2">{c.theme}</p>
                  <p className="text-xs font-medium text-ink-2 mb-3">{c.label}</p>
                  <p className="text-3xl mb-1" style={serif}>{c.value}</p>
                  <p className="text-xs text-ink-4">
                    {c.context.replace(/\.$/, "")}. {c.period}.
                  </p>
                </Link>
              </Reveal>
            ))}
          </div>
        </section>
      )}

      {/* LATEST */}
      <section className="max-w-5xl mx-auto px-6 py-16">
        <Reveal>
          <div className="flex items-end justify-between gap-4 mb-6">
            <div>
              <h2 className="text-2xl mb-1" style={serif}>
                Latest
              </h2>
              <p className="text-sm text-ink-3">Most recent research and reports.</p>
            </div>
            <Link href="/reports" className="text-sm text-accent hover:underline shrink-0">
              All reports →
            </Link>
          </div>
        </Reveal>

        <div className="grid gap-4 md:grid-cols-2">
          {latest.map((r, i) => (
            <Reveal key={r.key} delay={(i % 2) * 80}>
              <Link
                href={r.href}
                className="card card-hover group block h-full p-6 border-l-[3px]"
                style={{ borderLeftColor: r.accent }}
              >
                <p
                  className="text-xs font-medium uppercase tracking-wide mb-3"
                  style={{ color: r.accent }}
                >
                  {r.category}
                </p>
                {r.figure && (
                  <div className="mb-3">
                    <p className="text-4xl tabular-nums" style={{ ...serif, color: r.accent }}>
                      {r.figure}
                    </p>
                    {r.figureLabel && <p className="text-xs text-ink-4 mt-1">{r.figureLabel}</p>}
                  </div>
                )}
                <h3
                  className="text-lg mb-2 group-hover:text-accent transition-colors"
                  style={serif}
                >
                  {r.title}
                </h3>
                <p className="text-sm text-ink-2 leading-relaxed">{r.summary}</p>
              </Link>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="max-w-5xl mx-auto px-6 pb-20">
        <Reveal>
          <Subscribe />
        </Reveal>
      </section>
    </>
  );
}
