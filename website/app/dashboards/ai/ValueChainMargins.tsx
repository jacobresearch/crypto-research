import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import {
  CHIP_MAKERS,
  HYPERSCALERS,
  isCurrent,
  quarterly,
  valueAt,
  type Company,
  type QuarterPoint,
} from "@/lib/financials";
import { chartNotes } from "@/lib/notes";
import { quarterLabel, yearBefore } from "@/lib/quarters";

const START = "2019-01-01";
const MEASURES = [
  { key: "operating_margin", label: "Operating margin", unitLabel: "Operating income as a share of revenue, each quarter" },
  { key: "gross_margin", label: "Gross margin", unitLabel: "Gross profit as a share of revenue, each quarter" },
];
const GROUPS = [
  { label: "Hyperscalers", companies: HYPERSCALERS },
  { label: "Chip makers", companies: CHIP_MAKERS },
];

const pct = (value: number) => `${Math.round(value)}%`;
const lastOf = (points: QuarterPoint[]) => points[points.length - 1];

export default async function ValueChainMargins() {
  const all = [...HYPERSCALERS, ...CHIP_MAKERS];
  const fetched = await Promise.all(
    MEASURES.flatMap((m) => all.map((c) => quarterly(`${m.key}_${c.ticker.toLowerCase()}`, START))),
  );
  const data = (measure: string, c: Company) =>
    fetched[MEASURES.findIndex((m) => m.key === measure) * all.length + all.indexOf(c)];

  const operating = all.map((c) => ({ ...c, points: data("operating_margin", c) })).filter((c) => c.points.length);
  const latestQuarter = operating.map((c) => lastOf(c.points).quarter).sort().pop() ?? "";
  // By ticker: `operating` holds copies of the company entries.
  const current = (group: Company[]) =>
    operating.filter(
      (c) => group.some((g) => g.ticker === c.ticker) && isCurrent(c.points, latestQuarter),
    );
  if (current(CHIP_MAKERS).length === 0 || current(HYPERSCALERS).length < 2) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the margin data right now. Please check back shortly.
      </p>
    );
  }

  const views: QuarterView[] = MEASURES.flatMap((m) =>
    GROUPS.map((g) => ({
      metric: m.label,
      group: g.label,
      unitLabel: m.unitLabel,
      // A company drops out of a view if it stopped reporting the figure (Oracle's gross profit).
      series: g.companies
        .map((c) => ({ name: c.name, color: c.color, dashed: c.dashed, data: data(m.key, c) }))
        .filter((s) => isCurrent(s.data, latestQuarter)),
    })),
  ).filter((v) => v.series.length > 0);

  const best = (cs: typeof operating) => cs.reduce((a, b) => (lastOf(b.points).value > lastOf(a.points).value ? b : a));
  const topChip = best(current(CHIP_MAKERS));
  const topHyperscaler = best(current(HYPERSCALERS));
  const changes = current(HYPERSCALERS).flatMap((c) => {
    const now = lastOf(c.points);
    const before = valueAt(c.points, yearBefore(now.quarter));
    return before === undefined ? [] : [{ ...c, now: now.value, before, change: now.value - before }];
  });
  const fell = changes.filter((c) => c.change < -1);
  const steepest = changes.reduce((a, b) => (b.change < a.change ? b : a), changes[0]);
  const nvidiaGross = data("gross_margin", CHIP_MAKERS[0]);

  return (
    <QuarterlyLinesCard
      title="Margins across the AI value chain"
      what={`${topChip.name} keeps ${pct(lastOf(topChip.points).value)} of its revenue as operating profit, against ${pct(lastOf(topHyperscaler.points).value)} for the most profitable hyperscaler, ${topHyperscaler.name}. So far the chip makers earn the highest margins from the AI build-out.`}
      views={views}
      notes={chartNotes(
        [
          "The hyperscalers' capex is the chip makers' revenue. It shows up in chip makers' results straight away, and in the hyperscalers' costs only gradually, as depreciation over the following years.",
          steepest && fell.length
            ? `${fell.length} of the ${changes.length} hyperscalers had lower operating margins than a year earlier. ${steepest.name}'s fell furthest, from ${pct(steepest.before)} to ${pct(steepest.now)}.`
            : "The hyperscalers' operating margins have held up so far, despite the rise in capex.",
          nvidiaGross.length
            ? `NVIDIA's gross margin of ${pct(lastOf(nvidiaGross).value)} is what pricing power looks like. Competition from AMD and from chips the cloud companies design themselves would show up here first.`
            : "Chip makers' gross margins show their pricing power, and would be the first place competition shows up.",
        ],
        [
          "Watch hyperscaler depreciation. As this year's capex starts to depreciate, operating margins show whether revenue is keeping up.",
          "Watch NVIDIA's gross margin for signs that competition or customers' own chips are cutting into its pricing.",
          "The narrative weakens if hyperscaler margins keep falling without faster revenue growth, or if chip makers' margins drop as supply catches up with demand.",
        ],
        [
          `Operating margin: operating income ÷ revenue. Gross margin: gross profit ÷ revenue, where gross profit is reported or is revenue minus cost of revenue. Latest quarter shown: ${quarterLabel(latestQuarter)}.`,
          "Amazon's cost of sales leaves out fulfilment and technology costs, so its gross margin is not comparable with the others'. Oracle no longer reports gross profit or a cost of revenue, so it has no gross margin line.",
          "Each company's fiscal quarters are placed at the nearest calendar quarter end. Figures are for the whole company, as reported under US accounting rules; one-off charges are not removed.",
        ],
      )}
      source={{ label: "SEC EDGAR, company 10-Q and 10-K filings", href: "https://www.sec.gov/edgar/search/" }}
    />
  );
}
