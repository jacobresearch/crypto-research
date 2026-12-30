import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import { ROBOTICS_COMPANIES, isCurrent, quarterly, valueAt, type QuarterPoint } from "@/lib/financials";
import { chartNotes } from "@/lib/notes";
import { quarterLabel, yearBefore } from "@/lib/quarters";

const START = "2019-01-01";
const MEASURES = [
  { key: "operating_margin", label: "Operating margin", unitLabel: "Operating income as a share of revenue, each quarter" },
  { key: "gross_margin", label: "Gross margin", unitLabel: "Gross profit as a share of revenue, each quarter" },
];

const pct = (value: number) => `${Math.round(value)}%`;
const lastOf = (points: QuarterPoint[]) => points[points.length - 1];

export default async function RoboticsMargins() {
  const companies = ROBOTICS_COMPANIES;
  const fetched = await Promise.all(
    MEASURES.flatMap((m) => companies.map((c) => quarterly(`${m.key}_${c.ticker.toLowerCase()}`, START))),
  );
  const data = (measure: string, i: number) => fetched[MEASURES.findIndex((m) => m.key === measure) * companies.length + i];

  const withOperating = companies.map((c, i) => ({ ...c, points: data("operating_margin", i) })).filter((c) => c.points.length);
  const latestQuarter = withOperating.map((c) => lastOf(c.points).quarter).sort().pop() ?? "";
  const current = withOperating.filter((c) => isCurrent(c.points, latestQuarter));
  if (current.length < 3) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the robotics company margins right now. Please check back shortly.
      </p>
    );
  }

  const views: QuarterView[] = MEASURES.map((m) => ({
    metric: m.label,
    unitLabel: m.unitLabel,
    series: companies
      .map((c, i) => ({ name: c.name, color: c.color, data: data(m.key, i) }))
      .filter((s) => isCurrent(s.data, latestQuarter)),
  })).filter((v) => v.series.length > 0);

  const ranked = [...current].sort((a, b) => lastOf(b.points).value - lastOf(a.points).value);
  const [top, bottom] = [ranked[0], ranked[ranked.length - 1]];
  const changes = current.flatMap((c) => {
    const now = lastOf(c.points);
    const before = valueAt(c.points, yearBefore(now.quarter));
    return before === undefined ? [] : [{ ...c, now: now.value, before, change: now.value - before }];
  });
  const improved = changes.filter((c) => c.change > 1);
  const biggest = changes.length ? changes.reduce((a, b) => (Math.abs(b.change) > Math.abs(a.change) ? b : a)) : undefined;
  const lossMaking = current.filter((c) => lastOf(c.points).value < 0);
  const missing = companies.filter((c) => !current.some((x) => x.ticker === c.ticker));

  return (
    <QuarterlyLinesCard
      title="Margins at US robotics companies"
      what={`${top.name} (${top.business}) keeps ${pct(lastOf(top.points).value)} of its revenue as operating profit, the most of the US-listed robotics companies here. ${bottom.name} (${bottom.business}) keeps ${pct(lastOf(bottom.points).value)}.`}
      views={views}
      notes={chartNotes(
        [
          "Margins show where in robotics the profits are. Companies with an installed base that earns recurring revenue, such as instruments and accessories used in each surgery, can keep far more of each sale than those still building out their systems.",
          biggest
            ? `${improved.length} of the ${changes.length} companies had higher operating margins than a year earlier. ${biggest.name}'s moved most, from ${pct(biggest.before)} to ${pct(biggest.now)}.`
            : "Margins can be compared with a year earlier once there are four more quarters of data.",
          lossMaking.length
            ? `${lossMaking.map((c) => c.name).join(" and ")} ${lossMaking.length === 1 ? "is" : "are"} not yet profitable on an operating basis: growth is still costing more than it earns.`
            : "All of them are profitable on an operating basis.",
        ],
        [
          "Watch gross margins for pricing: competition from Chinese makers would show up there first.",
          "Watch the factory automation companies, Rockwell and Cognex, for the industrial investment cycle in the US.",
          "The narrative weakens if margins fall as revenue grows, which would mean the companies are buying growth with lower prices.",
        ],
        [
          `Operating margin: operating income ÷ revenue. Gross margin: gross profit ÷ revenue, where gross profit is reported or is revenue minus cost of revenue. Latest quarter shown: ${quarterLabel(latestQuarter)}.`,
          "Figures are for the whole company, as reported under US accounting rules, so they include businesses other than robots: Teradyne's are mostly chip testing equipment. One-off charges are not removed.",
          "Each company's fiscal quarters are placed at the nearest calendar quarter end.",
          ...(missing.length ? [`${missing.map((c) => c.name).join(" and ")} ${missing.length === 1 ? "is" : "are"} left out: no recent operating income in its filings.`] : []),
        ],
      )}
      source={{ label: "SEC EDGAR, company 10-Q and 10-K filings", href: "https://www.sec.gov/edgar/search/" }}
    />
  );
}
