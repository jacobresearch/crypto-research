import Link from "next/link";
import CardActions from "@/components/CardActions";
import ChartNotes from "@/components/ChartNotes";
import { chartId } from "@/lib/share";
import MonthlyLinesCard, { type MonthSeries } from "@/components/MonthlyLinesCard";
import SignalChart from "@/components/SignalChart";
import { fetchSignalHistory } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import { protocolResearch } from "../../reports/data";

export const metadata = { title: "Fintech — Market Intelligence — Jacob Joseph" };
export const revalidate = 3600;
const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

// Robinhood November 2026 monthly metrics, average daily volumes.
// Month, event contracts (M), options (M), app crypto ($M), Bitstamp ($M).
const rows = [
  ["2025-11",100,10.4,400,553],
  ["2025-12",94,9.3,261,423],
  ["2026-01",110,10,281,458],
  ["2026-02",86,9.5,336,557],
  ["2026-03",97,9.4,184,390],
  ["2026-04",107,10.7,180,217],
  ["2026-05",126,11.6,190,203],
  ["2026-06",213,15.1,230,313],
  ["2026-07",197,14.7,139,213],
  ["2026-08",152,13.9,239,326],
  ["2026-09",187,13.7,297,416],
  ["2026-10",190,13.1,219,328],
  ["2026-11",217,13.9,217,279],
] as const;

function series(column: 1 | 2 | 3 | 4, label: string, color: string) {
  return { label, color, data: rows.map((row, i) => ({
    date: row[0],
    value: 100 * (row[column] / rows[0][column] - 1),
    altValue: i ? 100 * (row[column] / rows[i-1][column] - 1) : undefined,
  })) };
}

const app = series(3, "App crypto", "var(--accent)");
const charts = [
  {
    title: "Where did trading pick up?",
    lines: [series(1, "Events", "var(--pos)"), series(2, "Options", "var(--warn)"), app],
    what: "In November 2026, Robinhood averaged 217 million event contracts per day, up 117% in a year. Options rose 34% to 13.9 million contracts per trading day. Crypto on the app fell 46% to $217 million per day.",
    notes: chartNotes(
      [
        "Trading activity on Robinhood has shifted away from crypto and towards event contracts and options over the past year.",
        "Event contracts are a newer product with less settled regulation, so the fastest growth also carries the most policy risk.",
      ],
      [
        "Watch whether event volumes hold up outside big sports and political calendars, and how regulators treat sports contracts.",
        "The shift looks temporary if app crypto volume recovers with crypto prices while event volume fades.",
      ],
      [
        "Product mix: each product is indexed to its own November 2025 level, so contracts and dollars can be compared by growth.",
        "Growth in volume is not growth in revenue, because each product earns a different fee.",
      ],
    ),
  },
  {
    title: "Was the crypto slowdown specific to the app?",
    lines: [app, series(4, "Bitstamp", "var(--accent-2)")],
    what: "Bitstamp daily volume also fell, from $553 million to $279 million. The two venues serve different customers, but the declines were similar.",
    notes: chartNotes(
      [
        "Similar falls on two different venues point to a weaker crypto market rather than a problem with the Robinhood app.",
        "Robinhood owns Bitstamp, so its crypto business was hit on both sides at once.",
      ],
      [
        "Watch for the two lines to separate. If Bitstamp recovers and the app does not, retail traders are staying away.",
        "Compare with total exchange volumes to see whether Robinhood is losing share or falling with the market.",
      ],
      [
        "Control group: Bitstamp serves different customers, so it helps separate a market-wide fall from one specific to the app.",
        "Two venues are a small comparison, so this is a clue and not proof. Adding them together would hide how much activity came through the app.",
      ],
    ),
  },
];

const ROBINHOOD_SOURCE = "https://investors.robinhood.com/static-files/eb171bb8-73fe-4b57-8747-e927f7577d75";

const [research] = protocolResearch.filter((r) => r.slug === "race-for-the-financial-super-app");

// Companies with quarterly revenue in the SEC's company facts, from app.signals.convergence.
const REVENUE_COMPANIES = [
  { ticker: "HOOD", name: "Robinhood", color: "var(--chart-1)" },
  { ticker: "COIN", name: "Coinbase", color: "var(--chart-2)" },
  { ticker: "SCHW", name: "Charles Schwab", color: "var(--chart-3)" },
  { ticker: "IBKR", name: "Interactive Brokers", color: "var(--chart-4)" },
];
const REVENUE_SINCE = "2023-01-01";

/** "2026-09-30" to "2026-07", the first month of its quarter. */
const quarterStart = (date: string) =>
  `${date.slice(0, 4)}-${String(Math.floor((Number(date.slice(5, 7)) - 1) / 3) * 3 + 1).padStart(2, "0")}`;
const quarterName = (month: string) => `Q${Math.floor((Number(month.slice(5)) - 1) / 3) + 1} ${month.slice(0, 4)}`;
const moved = (v: number) => `${v < 0 ? "fell" : "grew"} ${Math.abs(v).toFixed(0)}%`;

async function RevenueGrowth() {
  const histories = await Promise.all(
    REVENUE_COMPANIES.map((c) => fetchSignalHistory(`revenue_growth_yoy_${c.ticker.toLowerCase()}`, REVENUE_SINCE)),
  );
  const series: MonthSeries[] = REVENUE_COMPANIES.map((c, i) => ({
    name: c.name,
    color: c.color,
    data: Object.fromEntries(histories[i].map((p) => [quarterStart(p.date), p.value])),
  })).filter((s) => Object.keys(s.data).length >= 4);
  if (series.length < 3) {
    return <p className="card p-6 text-sm text-ink-3">Unable to load revenue growth right now. Please check back shortly.</p>;
  }
  const latest = series.map((s) => Object.keys(s.data).sort().pop() as string).sort().pop() as string;
  const current = series.filter((s) => s.data[latest] !== undefined).sort((a, b) => b.data[latest] - a.data[latest]);
  const [top, bottom] = [current[0], current[current.length - 1]];

  return (
    <MonthlyLinesCard
      title="Revenue growth: brokers and crypto exchanges"
      what={`In ${quarterName(latest)}, ${top.name}'s revenue ${moved(top.data[latest])} on a year earlier and ${bottom.name}'s ${moved(
        bottom.data[latest],
      )}.`}
      unitLabel="Revenue, change on the same quarter a year earlier, %"
      unit="percent"
      period="quarter"
      series={series}
      notes={chartNotes(
        [
          "Retail trading platforms and crypto exchanges earn most of their revenue from trading, so their growth swings with crypto prices and market activity far more than traditional brokers'.",
          "Traditional brokers earn more from interest on customer cash, which makes their revenue steadier but tied to interest rates.",
          "The companies are converging: brokers are adding crypto and prediction markets while crypto exchanges add stocks and derivatives.",
        ],
        [
          "Watch the gap between crypto-heavy platforms and traditional brokers: it widens in crypto booms and narrows in downturns.",
          "Watch for revenue from newer products, such as prediction markets and tokenized stocks, which would make growth less tied to crypto.",
          "The super-app narrative weakens if diversified platforms grow no faster than single-product ones.",
        ],
        [
          "Revenue from each company's quarterly filings, in the SEC's company facts, compared with the same quarter a year earlier.",
          "Companies that report only once a year (Bullish, eToro, Webull and Nu) are left out; Bullish's and eToro's reported revenue may include gross trading volume.",
        ],
      )}
      source={{ label: "Company 10-Q and 10-K filings, SEC EDGAR", href: "https://www.sec.gov/edgar/search/" }}
    />
  );
}

export default async function FintechPage() {
  return <section>
    <h1 className="text-4xl mb-2" style={serif}>Fintech</h1>
    <p className="text-sm text-ink-3 mb-10">Brokerages, trading apps and the convergence of financial apps.</p>
    <h2 className="text-2xl mb-4" style={serif}>Revenue Growth</h2>
    <div className="grid items-start gap-6 lg:grid-cols-2 mb-12"><RevenueGrowth /></div>
    <p className="text-xs uppercase tracking-widest text-ink-3">Retail Risk · Robinhood · November 2025 – November 2026</p>
    <h2 className="text-3xl my-4" style={serif}>Event trading doubled while crypto slowed</h2>
    <p className="text-ink-2">Compare changes in average daily volume across products. Contract counts and dollar volumes measure different things, so the charts compare growth rates. They cannot tell us whether the same traders switched products.</p>
    {charts.map(chart => <article key={chart.title} id={chartId(chart.title)} className="chart-card border-t border-line mt-9 pt-6 scroll-mt-32">
      <div className="flex items-start justify-between gap-3 mb-4">
        <h3 className="text-xl" style={serif}><a href={`#${chartId(chart.title)}`} className="hover:text-accent transition-colors">{chart.title}</a></h3>
        <CardActions id={chartId(chart.title)} title={chart.title} table={chart.lines.flatMap(line => line.data.map(p => ({ series: line.label, month: p.date, change_since_nov_2025_pct: p.value, monthly_change_pct: p.altValue })))} />
      </div>
      <p className="text-sm leading-relaxed mb-5 text-ink-2">{chart.what}</p>
      <ChartNotes notes={chart.notes}>
        <SignalChart series={chart.lines} unit="%" altUnit="%" primaryModeLabel="Since Nov 2025" altModeLabel="Monthly change" altChartType="bar" enableBrush />
      </ChartNotes>
      <p className="text-xs text-ink-3 mt-5">Source: <a className="underline" href={ROBINHOOD_SOURCE}>Robinhood monthly operating data, investor relations</a></p>
    </article>)}
    <footer className="mt-8 text-xs text-ink-3">Changes use Robinhood&apos;s rounded daily averages.</footer>
    {research && <div className="mt-12">
      <h2 className="text-2xl mb-4" style={serif}>Latest research</h2>
      <article className="border-t border-line py-4">
        <p className="text-sm text-ink-3">{research.date}</p>
        <Link href={`/reports/${research.slug}`} className="hover:text-accent underline underline-offset-4">{research.title}</Link>
      </article>
    </div>}
  </section>;
}
