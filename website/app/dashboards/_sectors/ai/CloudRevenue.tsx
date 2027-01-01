import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import type { CloudRevenueData } from "@/lib/cloudRevenue";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import { quarterLabel, yearBefore } from "@/lib/quarters";

const usd = (millions: number) => `$${(millions / 1000).toFixed(1)}B`;
const pct = (v: number) => `${Math.round(v)}%`;
/** "grew 39%" or "fell 3%". */
const moved = (v: number) => (v < 0 ? `fell ${pct(-v)}` : `grew ${pct(v)}`);

type Quarters = Record<string, number>;
/** One point for each quarter that has a figure a year earlier. */
const againstYearBefore = (quarters: Quarters, measure: (now: number, before: number) => number) =>
  Object.keys(quarters)
    .sort()
    .flatMap((q) => (quarters[yearBefore(q)] ? [{ quarter: q, value: Number(measure(quarters[q], quarters[yearBefore(q)]).toFixed(3)) }] : []));
const growthPct = (now: number, before: number) => (now / before - 1) * 100;

export default async function CloudRevenue() {
  const data = await fetchSignalMetadata<CloudRevenueData>("cloud_revenue");
  const latest = data?.latest_quarter;
  const before = latest && yearBefore(latest);
  const twoBefore = before && yearBefore(before);
  const aws = data?.companies.AMZN.quarters;
  const google = data?.companies.GOOGL.quarters;
  if (!data || !latest || !before || !twoBefore || !aws?.[twoBefore] || !google?.[twoBefore]) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the cloud revenue data right now. Please check back shortly.
      </p>
    );
  }

  const awsGrowth = growthPct(aws[latest], aws[before]);
  const googleGrowth = growthPct(google[latest], google[before]);
  const awsGrowthBefore = growthPct(aws[before], aws[twoBefore]);
  const googleGrowthBefore = growthPct(google[before], google[twoBefore]);
  const awsAdded = aws[latest] - aws[before];
  const googleAdded = google[latest] - google[before];
  const ratio = aws[latest] / google[latest];
  const ratioBefore = aws[before] / google[before];
  const faster = [awsGrowth > awsGrowthBefore && "AWS", googleGrowth > googleGrowthBefore && "Google Cloud"].filter(Boolean);

  const lines = (data_: (quarters: Quarters) => { quarter: string; value: number }[]) => [
    // Same colours as Amazon and Alphabet in the other charts on this page.
    { name: "AWS", color: "var(--chart-4)", strong: true, data: data_(aws) },
    { name: "Google Cloud", color: "var(--chart-2)", strong: true, data: data_(google) },
  ];
  const views: QuarterView[] = [
    {
      metric: "Revenue",
      unitLabel: "Cloud segment revenue, US$ billions per quarter",
      unit: "usdBillions",
      series: lines((quarters) => Object.keys(quarters).sort().map((q) => ({ quarter: q, value: quarters[q] / 1000 }))),
    },
    {
      metric: "Growth",
      unitLabel: "Cloud segment revenue, % change on the same quarter a year earlier",
      series: lines((quarters) => againstYearBefore(quarters, growthPct)),
    },
    {
      metric: "Revenue added",
      unitLabel: "Increase in quarterly revenue on the same quarter a year earlier, US$ billions",
      unit: "usdBillions",
      series: lines((quarters) => againstYearBefore(quarters, (now, prior) => (now - prior) / 1000)),
    },
  ];

  return (
    <QuarterlyLinesCard
      title="AWS and Google Cloud revenue"
      what={`AWS revenue ${moved(awsGrowth)} on a year earlier to ${usd(aws[latest])} in ${quarterLabel(latest)}. Google Cloud ${moved(
        googleGrowth,
      )} to ${usd(google[latest])}. A year earlier the two were growing ${pct(awsGrowthBefore)} and ${pct(googleGrowthBefore)}.`}
      views={views}
      notes={chartNotes(
        [
          faster.length === 2
            ? "Both are growing faster than a year ago. Cloud is where much of the AI capex has to earn its return, so faster growth supports the case for the spending."
            : faster.length === 1
              ? `Only ${faster[0]} is growing faster than a year ago. Cloud is where much of the AI capex has to earn its return, so slower growth weakens the case for the spending.`
              : "Both are growing more slowly than a year ago. Cloud is where much of the AI capex has to earn its return, so slower growth weakens the case for the spending.",
          googleAdded > awsAdded
            ? `Google Cloud added more revenue over the year than AWS, ${usd(googleAdded)} against ${usd(awsAdded)}, from a smaller base.`
            : `AWS added more revenue over the year than Google Cloud, ${usd(awsAdded)} against ${usd(googleAdded)}.`,
          `AWS is ${ratio.toFixed(1)} times the size of Google Cloud, compared with ${ratioBefore.toFixed(1)} times a year earlier.`,
        ],
        [
          "Compare cloud growth with capex growth at the same companies: the spending is paying off faster when the gap between them narrows.",
          "Watch how much of Google Cloud's growth comes from selling TPU systems. Hardware sales can be less regular than cloud usage.",
          "The case for the spending weakens if cloud growth slows while capex guidance keeps rising.",
        ],
        [
          "AWS: net sales of Amazon's AWS segment. Google Cloud: revenues of Alphabet's Google Cloud segment. Both are total cloud revenue, because neither company's results table separates AI.",
          "The two are not like for like. Google Cloud includes Google Workspace subscriptions, and since Q2 2026 Alphabet's releases also describe product revenue, mainly from selling TPU systems.",
          "Microsoft is left out because it publishes Azure's growth rate but no quarterly dollar figure.",
        ],
      )}
      source={{ label: "Amazon and Alphabet quarterly earnings releases, SEC EDGAR", href: data.source }}
    />
  );
}
