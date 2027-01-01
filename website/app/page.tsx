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
import {
  daysAgoISO,
  fetchLatestSignals,
  fetchSignalHistory,
  formatShortDate,
} from "@/lib/market";
import { briefings, longDate } from "@/lib/briefings";
import Sparkline from "@/components/Sparkline";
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

type SignalCard = {
  name: string;
  title: string;
  blurb: string;
  value: number;
  decimals: number;
  suffix: string;
  date: string;
  history: number[];
  color: string;
};

const RATE_SIGNALS = [
  {
    name: "yield_curve_2s10s",
    title: "10Y–2Y Yield Curve",
    blurb: "Spread between long and short rates.",
  },
  {
    name: "dgs10_velocity",
    title: "10Y Yield Velocity",
    blurb: "Change in the 10Y yield over 10 sessions.",
  },
  {
    name: "dfii10_velocity",
    title: "10Y Real Yield Velocity",
    blurb: "Change in the inflation-adjusted 10Y over 10 sessions.",
  },
] as const;

async function getSignalCards(): Promise<{ cards: SignalCard[]; signalCount: number }> {
  const latest = await fetchLatestSignals();
  const rateStart = daysAgoISO(180);

  const [rateHistories, capexHistory] = await Promise.all([
    Promise.all(RATE_SIGNALS.map((s) => fetchSignalHistory(s.name, rateStart))),
    fetchSignalHistory("hyperscaler_capex_growth_yoy_agg", "2023-01-01"),
  ]);

  const cards: SignalCard[] = [];

  RATE_SIGNALS.forEach((s, i) => {
    const point = latest[s.name];
    if (point?.value === null || point?.value === undefined) return;
    cards.push({
      ...s,
      value: Math.round(point.value * 100),
      decimals: 0,
      suffix: " bps",
      date: point.date,
      history: rateHistories[i].map((p) => p.value),
      color: "var(--series-exchange)",
    });
  });

  const capex = latest.hyperscaler_capex_growth_yoy_agg;
  if (capex?.value !== null && capex?.value !== undefined) {
    cards.push({
      name: "hyperscaler_capex",
      title: "Hyperscaler Capex YoY",
      blurb: "AMZN, GOOGL, META and MSFT combined.",
      value: capex.value,
      decimals: 1,
      suffix: "%",
      date: capex.date,
      history: capexHistory.map((p) => p.value),
      color: "var(--series-institutional)",
    });
  }

  return { cards, signalCount: Object.keys(latest).length };
}

export default async function Home() {
  const latest = getLatestItems(6);
  const [briefing] = briefings();
  const { cards, signalCount } = await getSignalCards();
  const reportCount = allReports().length + protocolResearch.length;
  const firstYear = Math.min(...allReports().map((r) => r.year));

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
            <dl className="grid grid-cols-3 gap-6 max-w-lg mb-10">
              <div>
                <dt className="text-xs mb-1" style={{ color: "var(--hero-ink-2)" }}>Reports published</dt>
                <dd className="text-3xl sm:text-4xl" style={serif}>
                  <CountUp value={reportCount} suffix="+" />
                </dd>
              </div>
              <div>
                <dt className="text-xs mb-1" style={{ color: "var(--hero-ink-2)" }}>Publishing since</dt>
                <dd className="text-3xl sm:text-4xl" style={serif}>
                  {firstYear}
                </dd>
              </div>
              {signalCount > 0 && (
                <div>
                  <dt className="text-xs mb-1" style={{ color: "var(--hero-ink-2)" }}>Live signals</dt>
                  <dd className="text-3xl sm:text-4xl" style={serif}>
                    <CountUp value={signalCount} />
                  </dd>
                </div>
              )}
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
                <p className="text-sm text-ink-3">Updated daily from the market-terminal pipeline.</p>
              </div>
              <Link href="/dashboards" className="text-sm text-accent hover:underline shrink-0">
                All categories →
              </Link>
            </div>
          </Reveal>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {cards.map((c, i) => (
              <Reveal key={c.name} delay={i * 80}>
                <Link
                  href={c.name === "hyperscaler_capex" ? "/dashboards/ai#hyperscaler-capex" : "/dashboards/macro#yields"}
                  className="card card-hover block p-5 h-full"
                >
                  <p className="text-xs font-medium text-ink-2 mb-3">{c.title}</p>
                  <p className="text-3xl mb-1" style={serif}>
                    <CountUp
                      value={c.value}
                      decimals={c.decimals}
                      prefix={c.value > 0 ? "+" : ""}
                      suffix={c.suffix}
                    />
                  </p>
                  <p className="text-xs text-ink-4 mb-4">
                    {c.blurb} As of {formatShortDate(c.date)}.
                  </p>
                  <Sparkline values={c.history} color={c.color} />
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
