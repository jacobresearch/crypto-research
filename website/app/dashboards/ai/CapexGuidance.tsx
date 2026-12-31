import MonthlyLinesCard, { type MonthSeries } from "@/components/MonthlyLinesCard";
import RankedBarsCard, { type RankedRow } from "@/components/RankedBarsCard";
import { formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

/** The capex_guidance signal's metadata, written by market-terminal/app/signals/capex_guidance.py. */
type Update = { filed: string; low: number; high: number; mid: number; metric: string; quote: string; source: string };
type CapexGuidanceData = {
  as_of: string;
  companies: Record<
    string,
    {
      name: string;
      includes_finance_leases: boolean;
      actual_capex: Record<string, number>;
      years: Record<
        string,
        {
          guidance: Update[];
          first_mid: number;
          last_mid: number;
          revision_pct: number | null;
          actual?: number;
          vs_last_guidance?: "below" | "within" | "above";
        }
      >;
    }
  >;
  source_guidance: string;
  source_actuals: string;
};

const COLORS = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)", "var(--chart-5)", "var(--chart-6)"];
const SOURCE = { label: "Company earnings releases and 10-K filings, SEC EDGAR", href: "https://www.sec.gov/edgar/search/" };
const usd = (bn: number) => `$${bn >= 100 ? Math.round(bn) : bn.toFixed(1)}B`;
const range = (u: Update) => (u.low === u.high ? usd(u.low) : `${usd(u.low)}–${usd(u.high)}`);
const fiscal = (ticker: string, year: string) => (ticker === "ORCL" ? `fiscal ${year}` : year);
const FRAMEWORK = [
  "Guidance: every full-year capital expenditure figure the company gave in its quarterly earnings release, read from the release on SEC EDGAR and checked against its quoted sentence. A range is shown by its midpoint.",
  "Actual: full-year payments for property, plant and equipment from each company's 10-K. Meta's guidance and actual both include principal payments on finance leases, as Meta defines its capex.",
  "Microsoft gives capex guidance only on its earnings calls, so it has no guidance here. Oracle's fiscal year ends in May.",
];

function Unavailable() {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the capex guidance right now. Please check back shortly.
    </p>
  );
}

function GuidancePath({ data }: { data: CapexGuidanceData }) {
  const series: MonthSeries[] = [];
  for (const [ticker, c] of Object.entries(data.companies)) {
    for (const [year, entry] of Object.entries(c.years)) {
      if (entry.guidance.length < 1) continue;
      series.push({
        name: `${c.name} ${fiscal(ticker, year)}`,
        color: COLORS[series.length % COLORS.length],
        data: Object.fromEntries(entry.guidance.map((u) => [u.filed.slice(0, 7), u.mid])),
      });
    }
  }
  const revised = Object.entries(data.companies)
    .flatMap(([ticker, c]) => Object.entries(c.years).map(([year, e]) => ({ name: `${c.name} ${fiscal(ticker, year)}`, e })))
    .filter((x) => x.e.guidance.length > 1)
    .sort((a, b) => (b.e.revision_pct ?? 0) - (a.e.revision_pct ?? 0));
  if (series.length < 2 || !revised.length) return <Unavailable />;
  const [top] = revised;
  const cuts = revised.filter((x) => (x.e.revision_pct ?? 0) < 0).length;
  const first = top.e.guidance[0];
  const last = top.e.guidance[top.e.guidance.length - 1];

  return (
    <MonthlyLinesCard
      title="How capex guidance moved"
      what={`${top.name} guidance went from ${range(first)} in ${formatMonth(`${first.filed.slice(0, 7)}-01`)} to ${range(last)} in ${formatMonth(
        `${last.filed.slice(0, 7)}-01`,
      )}. ${revised.filter((x) => (x.e.revision_pct ?? 0) > 0).length} of the ${revised.length} company-years with more than one update were revised up.`}
      unitLabel="Full-year capital expenditure guidance at each earnings release (midpoint of the range), US$ billions"
      unit="usdBillions"
      series={series}
      notes={chartNotes(
        [
          "Guidance revisions are the earliest hard signal of the AI build-out's pace: each one commits a company to spending before it shows in reported capex.",
          cuts === 0
            ? "Revisions have only gone up in this period. Raising guidance mid-year means demand for compute is running ahead of plans made only months earlier."
            : `${cuts} of the revised company-years were cut, a sign that some build-outs are being paced more cautiously.`,
          "Each dollar of capex becomes depreciation over the following years, so today's guidance sets tomorrow's pressure on margins.",
        ],
        [
          "Watch the first guidance for each new year: a smaller step-up than the last would be the first sign of the cycle slowing.",
          cuts === 0 ? "Watch for the first mid-year cut, which has not happened in this period." : "Watch whether cuts spread to other companies.",
          "The AI investment narrative weakens if guidance rises while cloud revenue growth slows, because returns on the spending would be falling.",
        ],
        FRAMEWORK,
      )}
      source={SOURCE}
    />
  );
}

function GuidanceVsActual({ data }: { data: CapexGuidanceData }) {
  const rows: RankedRow[] = Object.entries(data.companies)
    .flatMap(([ticker, c]) =>
      Object.entries(c.years)
        .filter(([, e]) => e.actual !== undefined)
        .map(([year, e]) => {
          const firstU = e.guidance[0];
          const lastU = e.guidance[e.guidance.length - 1];
          return {
            name: `${c.name} ${fiscal(ticker, year)}`,
            value: e.actual as number,
            label: usd(e.actual as number),
            details: [
              ["First guidance", range(firstU)],
              ["Last guidance", range(lastU)],
              ["Spent against last guidance", e.vs_last_guidance ?? "n/a"],
            ] as [string, string][],
          };
        }),
    )
    .sort((a, b) => b.value - a.value);
  if (rows.length < 2) return <Unavailable />;
  const above = rows.filter((r) => r.details?.[2][1] === "above").length;
  const finished = Object.values(data.companies).flatMap((c) => Object.values(c.years).filter((e) => e.actual !== undefined));
  const overFirst = finished.filter((e) => (e.actual as number) > e.first_mid).length;

  return (
    <RankedBarsCard
      title="Capex guidance against what was spent"
      what={`In the ${rows.length} finished years with guidance, ${above === 0 ? "no company" : above === 1 ? "one company" : `${above} companies`} spent more than the top of ${above === 1 ? "its" : "their"} final guidance, and ${
        overFirst === finished.length ? "every one" : `${overFirst}`
      } spent more than its first guidance.`}
      unitLabel="Full-year capital expenditure, US$ (hover for first and last guidance)"
      rows={rows}
      notes={chartNotes(
        [
          "Comparing what was spent with what was first guided shows how far each company underestimated its own needs at the start of the year.",
          "Spending at or above the top of the final range means the constraint was supply (chips, power, construction) rather than willingness to spend.",
          "Guidance has been a floor rather than a ceiling, which matters for suppliers planning on these budgets.",
        ],
        [
          "Watch whether spending lands inside the range as supply constraints ease.",
          "Watch the gap between first guidance and actual: a narrowing gap would mean companies are planning their build-outs more confidently.",
          "The narrative weakens if a company spends below its guidance, which would suggest projects being deferred.",
        ],
        FRAMEWORK,
      )}
      source={SOURCE}
    />
  );
}

export default async function CapexGuidance() {
  const data = await fetchSignalMetadata<CapexGuidanceData>("capex_guidance");
  if (!data) return <Unavailable />;
  return (
    <>
      <GuidancePath data={data} />
      <GuidanceVsActual data={data} />
    </>
  );
}
