import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import { dataCenter, deckName, figure, quarterName, series, yearBefore, type DeckCompany, type DeckMetricsData } from "@/lib/decks";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import { PROFILES, profileFor } from "@/lib/profiles";
import { sectorContent } from "@/lib/sectors/content";
import { chartHref } from "@/lib/sectors/views";

export const revalidate = 3600;
export const dynamicParams = false;

export function generateStaticParams() {
  return PROFILES.map((p) => ({ ticker: p.ticker.toLowerCase() }));
}

type Params = { params: Promise<{ ticker: string }> };

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { ticker } = await params;
  const p = profileFor(ticker);
  return p
    ? {
        title: `${p.name} (${p.ticker}) — Company profile — Jacob Joseph`,
        description: `${p.name}'s segment revenue, margins, free cash flow and guidance, from its quarterly investor presentations.`,
      }
    : {};
}

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const usd = (v: number) => `${v < 0 ? "−" : ""}$${Math.abs(v).toFixed(1)}B`;
const signed = (now: number, before?: number) =>
  before ? ` (${now >= before ? "+" : "−"}${Math.round(Math.abs(now / before - 1) * 100)}% y/y)` : "";

function Stat({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="card p-5">
      <p className="text-xs text-ink-3 mb-1">{label}</p>
      <p className="text-2xl tabular-nums" style={serif}>
        {value}
      </p>
      {note && <p className="text-xs text-ink-3 mt-1">{note}</p>}
    </div>
  );
}

export default async function CompanyProfilePage({ params }: Params) {
  const { ticker } = await params;
  const p = profileFor(ticker);
  if (!p) notFound();
  const data = await fetchSignalMetadata<DeckMetricsData>("company_deck_metrics");
  const c: DeckCompany | undefined = data?.companies[p.ticker];

  // Where the company sits in each sector's value chain, from the sector pages.
  const roles = sectorContent.flatMap((s) =>
    s.valueChain.flatMap((layer) =>
      layer.companies.filter((co) => co.name === p.name).map((co) => ({ sector: s.slug, layer: layer.layer, note: co.note })),
    ),
  );

  if (!c) {
    return (
      <div className="max-w-4xl mx-auto px-6 py-10 lg:py-16">
        <h1 className="text-4xl mb-2" style={serif}>
          {p.name}
        </h1>
        <p className="card p-6 text-sm text-ink-3">Unable to load {p.name}&apos;s figures right now. Please check back shortly.</p>
      </div>
    );
  }

  const quarters = Object.keys(c.quarters).sort();
  const reported = quarters.filter((q) => c.quarters[q].revenue?.own);
  const latest = reported[reported.length - 1];
  const before = yearBefore(latest);
  const read = (metric: string) => (q: string) => (metric === "data_center" ? dataCenter(c, q) : figure(c, q, metric));
  const revenue = figure(c, latest, "revenue")!;
  const dc = dataCenter(c, latest);
  const gm = figure(c, latest, "gross_margin_non_gaap");
  const fcf = figure(c, latest, "free_cash_flow");
  const next = [...quarters].reverse().find((q) => c.quarters[q].guide_revenue && !c.quarters[q].revenue?.own);
  const guide = next ? c.quarters[next].guide_revenue : undefined;

  const segmentView: QuarterView = {
    metric: "Revenue by segment",
    unitLabel: "US$ billions per quarter, as reported in each presentation",
    unit: "usdBillions",
    series: [
      { name: "Total revenue", color: "var(--ink-3)", dashed: true, data: series(c, "revenue") },
      ...p.segments
        .map((s) => ({ name: s.label, color: s.color, strong: true, data: series(c, read(s.metric)) }))
        .filter((s) => s.data.length > 0),
    ],
  };
  const marginView: QuarterView = {
    metric: "Gross margin",
    unitLabel: "Gross margin, percent of revenue",
    series: [
      { name: "Non-GAAP", color: "var(--chart-1)", strong: true, data: series(c, (q) => (c.quarters[q].gross_margin_non_gaap?.own ? figure(c, q, "gross_margin_non_gaap") : undefined)) },
      { name: "GAAP", color: "var(--chart-2)", data: series(c, (q) => (c.quarters[q].gross_margin_gaap?.own ? figure(c, q, "gross_margin_gaap") : undefined)) },
    ],
  };
  const profitView: QuarterView = {
    metric: "Profit and cash",
    unitLabel: "US$ billions per quarter",
    unit: "usdBillions",
    series: [
      { name: "Operating income (GAAP)", color: "var(--chart-1)", strong: true, data: series(c, "operating_income_gaap") },
      { name: "Net income (GAAP)", color: "var(--chart-2)", data: series(c, "net_income_gaap") },
      { name: "Free cash flow", color: "var(--chart-3)", strong: true, data: series(c, "free_cash_flow") },
    ].filter((s) => s.data.length > 0),
  };
  const guideView: QuarterView = {
    metric: "Outlook",
    unitLabel: "Reported revenue against the outlook midpoint given a quarter earlier, US$ billions",
    unit: "usdBillions",
    series: [
      { name: "Reported", color: "var(--chart-1)", strong: true, data: series(c, (q) => (c.quarters[q].revenue?.own ? figure(c, q, "revenue") : undefined)) },
      { name: "Outlook", color: "var(--ink-3)", dashed: true, data: series(c, "guide_revenue") },
    ],
  };
  const decks = [...c.decks].sort((a, b) => b.quarter.localeCompare(a.quarter));
  const figures = decks.reduce((n, d) => n + d.kept, 0);

  return (
    <div className="max-w-4xl mx-auto px-6 py-10 lg:py-16">
      <p className="text-xs font-medium uppercase tracking-wide text-accent mb-2">
        <Link href="/companies" className="hover:underline">
          Company profiles
        </Link>
      </p>
      <h1 className="text-4xl mb-2" style={serif}>
        {p.name} <span className="text-xl text-ink-3 align-middle tabular-nums">{p.ticker}</span>
      </h1>
      <div className="flex flex-wrap gap-2 mb-6">
        {p.sectors.map((s) => (
          <Link
            key={s.slug}
            href={`/dashboards/${s.slug}/companies`}
            className="rounded-full border border-line px-3 py-1 text-xs text-ink-2 hover:text-ink hover:border-ink-4"
          >
            {s.name}
          </Link>
        ))}
      </div>
      {roles.length > 0 && (
        <ul className="text-sm text-ink-2 leading-relaxed mb-8 space-y-1">
          {roles.map((r) => (
            <li key={`${r.sector}-${r.layer}`}>
              <span className="text-ink font-medium">{r.layer}:</span> {r.note}.
            </li>
          ))}
        </ul>
      )}

      <h2 className="text-2xl mb-4" style={serif}>
        {quarterName(latest)}
      </h2>
      <div className="grid gap-3 grid-cols-2 md:grid-cols-4 mb-3">
        <Stat label="Revenue" value={usd(revenue)} note={signed(revenue, figure(c, before, "revenue")).trim().replace(/[()]/g, "")} />
        {dc !== undefined && <Stat label="Data centre revenue" value={usd(dc)} note={signed(dc, dataCenter(c, before)).trim().replace(/[()]/g, "")} />}
        {gm !== undefined && <Stat label="Gross margin (non-GAAP)" value={`${gm.toFixed(1)}%`} />}
        {fcf !== undefined ? (
          <Stat label="Free cash flow" value={usd(fcf)} />
        ) : (
          figure(c, latest, "dc_operating_income") !== undefined &&
          dc && <Stat label="Data centre operating margin" value={`${Math.round((figure(c, latest, "dc_operating_income")! / dc) * 100)}%`} />
        )}
      </div>
      {guide && next && (
        <p className="text-sm text-ink-2 mb-10">
          Outlook for {quarterName(next)}: revenue of {usd(guide.value)}
          {guide.low !== undefined && guide.high !== undefined ? `, in a range of ${usd(guide.low)} to ${usd(guide.high)}` : ""}.
        </p>
      )}

      <div className="grid items-start gap-6 mb-12">
        <QuarterlyLinesCard
          title={`${p.name}: the quarters in numbers`}
          what={`${p.name} reported revenue of ${usd(revenue)} in ${quarterName(latest)}${signed(revenue, figure(c, before, "revenue"))}${
            dc !== undefined ? `, ${Math.round((dc / revenue) * 100)}% of it from data centres` : ""
          }.`}
          views={[segmentView, marginView, profitView, guideView]}
          notes={chartNotes(
            [
              "Segment revenue shows where growth comes from; the margin and cash views show whether it is turning into profit.",
              "The outlook view compares each quarter with what the company said it would be, the most direct test of its visibility into demand.",
            ],
            ["Watch the next outlook against the quarter just reported, and the data centre share of revenue."],
            [
              c.note,
              "Figures are as each presentation states them; a quarter without its own presentation is filled from a later one's comparison column.",
            ],
          )}
          source={{ label: `${p.name} investor relations`, href: p.irUrl }}
        />
      </div>

      {p.ticker === "NVDA" && (
        <p className="text-sm mb-12 flex flex-wrap gap-x-4 gap-y-1">
          {["Who buys NVIDIA's data centre chips", "NVIDIA and AMD in data centres", "Where the AI capex goes", "Guidance against results"].map((t) => (
            <Link key={t} href={chartHref("ai", t)} className="text-accent hover:underline underline-offset-4">
              {t} →
            </Link>
          ))}
        </p>
      )}
      {p.ticker === "AMD" && (
        <p className="text-sm mb-12 flex flex-wrap gap-x-4 gap-y-1">
          {["NVIDIA and AMD in data centres", "Guidance against results"].map((t) => (
            <Link key={t} href={chartHref("ai", t)} className="text-accent hover:underline underline-offset-4">
              {t} →
            </Link>
          ))}
        </p>
      )}

      <h2 className="text-2xl mb-1" style={serif}>
        Sources
      </h2>
      <p className="text-sm text-ink-3 mb-4">
        {figures} figures from {decks.length} quarterly presentations, each checked against the page it came from. The presentations are
        published on{" "}
        <a className="underline" href={p.irUrl}>
          {p.name}&apos;s investor relations site
        </a>
        .
      </p>
      <ul className="divide-y divide-line border-y border-line text-sm">
        {decks.map((d) => (
          <li key={d.sha256} className="py-2 flex justify-between gap-4">
            <span className="text-ink-2">{deckName(d.file)}</span>
            <span className="text-ink-3 tabular-nums shrink-0 text-right">
              {quarterName(d.quarter)}
              {c.periods?.[d.quarter]?.label && c.periods[d.quarter].label !== quarterName(d.quarter)
                ? ` (${c.periods[d.quarter].label}${c.periods[d.quarter].ends ? `, ended ${c.periods[d.quarter].ends}` : ""})`
                : ""}{" "}
              ·{" "}
              {d.kept > 0 ? (
                `${d.kept} figures`
              ) : (
                <span className="text-accent">extraction gap: no figures could be read (scanned or image-only)</span>
              )}
            </span>
          </li>
        ))}
      </ul>
      {data?.as_of && <p className="text-xs text-ink-4 mt-4">Figures updated {data.as_of}.</p>}
    </div>
  );
}
