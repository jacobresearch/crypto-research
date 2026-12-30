import Link from "next/link";
import ChartNotes from "@/components/ChartNotes";
import SignalChart from "@/components/SignalChart";
import { chartNotes } from "@/lib/notes";
import { protocolResearch } from "../../reports/data";

export const metadata = { title: "Fintech — Market Intelligence — Jacob Joseph" };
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

const [research] = protocolResearch.filter((r) => r.slug === "race-for-the-financial-super-app");

export default function FintechPage() {
  return <section>
    <h1 className="text-4xl mb-2" style={serif}>Fintech</h1>
    <p className="text-sm text-ink-3 mb-10">Payments, brokerages and the convergence of financial apps.</p>
    <p className="text-xs uppercase tracking-widest text-ink-3">Retail Risk · Robinhood · November 2025 – November 2026</p>
    <h2 className="text-3xl my-4" style={serif}>Event trading doubled while crypto slowed</h2>
    <p className="text-ink-2">Compare changes in average daily volume across products. Contract counts and dollar volumes measure different things, so the charts compare growth rates. They cannot tell us whether the same traders switched products.</p>
    {charts.map(chart => <article key={chart.title} className="border-t border-line mt-9 pt-6">
      <h3 className="text-xl mb-4" style={serif}>{chart.title}</h3>
      <p className="text-sm leading-relaxed mb-5 text-ink-2">{chart.what}</p>
      <ChartNotes notes={chart.notes}>
        <SignalChart series={chart.lines} unit="%" altUnit="%" primaryModeLabel="Since Nov 2025" altModeLabel="Monthly change" altChartType="bar" enableBrush />
      </ChartNotes>
    </article>)}
    <footer className="mt-8 text-xs text-ink-3">Monthly snapshot from <a className="underline" href="https://investors.robinhood.com/static-files/eb171bb8-73fe-4b57-8747-e927f7577d75">Robinhood investor relations</a>. Changes use rounded daily averages.</footer>
    {research && <div className="mt-12">
      <h2 className="text-2xl mb-4" style={serif}>Latest research</h2>
      <article className="border-t border-line py-4">
        <p className="text-sm text-ink-3">{research.date}</p>
        <Link href={`/reports/${research.slug}`} className="hover:text-accent underline underline-offset-4">{research.title}</Link>
      </article>
    </div>}
  </section>;
}
