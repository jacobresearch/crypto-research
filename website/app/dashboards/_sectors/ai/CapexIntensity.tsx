import QuarterlyLinesCard from "@/components/QuarterlyLinesCard";
import { HYPERSCALERS, quarterly, valueAt } from "@/lib/financials";
import { fetchLatestSignals } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import { quarterLabel, yearBefore } from "@/lib/quarters";

const START = "2019-01-01";
const BASE_YEAR = "2019";
const COMBINED = "Big four combined";

const pct = (value: number) => `${Math.round(value)}%`;

export default async function CapexIntensity() {
  const [combined, companies, latestSignals] = await Promise.all([
    quarterly("capex_to_revenue_agg", START),
    Promise.all(HYPERSCALERS.map((c) => quarterly(`capex_to_revenue_${c.ticker.toLowerCase()}`, START))),
    fetchLatestSignals(),
  ]);
  const latest = combined[combined.length - 1];
  const yearAgo = latest && valueAt(combined, yearBefore(latest.quarter));
  if (!latest || yearAgo === undefined) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the capex data right now. Please check back shortly.
      </p>
    );
  }

  const base = combined.filter((p) => p.quarter.startsWith(BASE_YEAR));
  const baseShare = base.length ? base.reduce((s, p) => s + p.value, 0) / base.length : undefined;
  const latestByCompany = HYPERSCALERS.map((c, i) => ({ ...c, point: companies[i][companies[i].length - 1] }))
    .filter((c) => c.point);
  const highest = latestByCompany.reduce((a, b) => (b.point.value > a.point.value ? b : a));
  const capexGrowth = latestSignals.hyperscaler_capex_growth_yoy_agg?.value;
  const revenueGrowth = latestSignals.hyperscaler_revenue_growth_yoy_agg?.value;

  return (
    <QuarterlyLinesCard
      title="Capex as a share of revenue"
      what={`Microsoft, Amazon, Alphabet and Meta together spent ${pct(latest.value)} of their revenue on capital expenditure in ${quarterLabel(latest.quarter)}, against ${pct(yearAgo)} a year earlier${baseShare !== undefined ? ` and ${pct(baseShare)} on average in ${BASE_YEAR}` : ""}. ${highest.name} spent the most for its size: ${pct(highest.point.value)} of revenue in its latest quarter${highest.point.value > 100 ? ", more than it took in" : ""}.`}
      views={[
        {
          metric: "Capex ÷ revenue",
          unitLabel: "Capital expenditure as a share of revenue, each quarter",
          reference: latestByCompany.some((c) => c.point.value > 90) ? { y: 100, label: "Capex equal to revenue" } : undefined,
          series: [
            ...HYPERSCALERS.map((c, i) => ({ name: c.name, color: c.color, dashed: c.dashed, data: companies[i] })),
            { name: COMBINED, color: "var(--ink)", strong: true, data: combined },
          ],
        },
      ]}
      notes={chartNotes(
        [
          capexGrowth != null && revenueGrowth != null
            ? `${capexGrowth > revenueGrowth ? "Spending is running ahead of sales" : "Sales are keeping pace with spending"}: the big four's capex grew ${Math.round(capexGrowth)}% on a year earlier, and their revenue ${Math.round(revenueGrowth)}%.`
            : latest.value > yearAgo
              ? "Spending is running ahead of sales: capex is taking a larger share of revenue than a year ago."
              : "Sales are keeping pace with spending: capex is taking no larger a share of revenue than a year ago.",
          "Capex turns into depreciation over the following years: the hyperscalers write servers off over about five to six years, and buildings over much longer. Margins come under pressure unless revenue catches up (see the margins chart).",
          `A share above 100% means the build-out is paid for partly from cash reserves, borrowing or customer prepayments, not from the quarter's sales.`,
        ],
        [
          "Watch free cash flow: operating cash flow minus capex. It shows how much of the build-out the business itself can still pay for.",
          "Watch capex guidance on earnings calls, which moves the next year's line before it appears in filings.",
          "The case for the spending weakens if the share keeps rising while revenue growth slows.",
        ],
        [
          "Capex: payments for property and equipment in the cash flow statement, for the whole company. AI spending is not reported separately, and Amazon's also covers warehouses and delivery.",
          "Each company's fiscal quarters are placed at the nearest calendar quarter end. The combined line adds up Microsoft, Amazon, Alphabet and Meta; Oracle is shown on its own, given its much smaller revenue.",
        ],
      )}
      source={{ label: "SEC EDGAR, company 10-Q and 10-K filings", href: "https://www.sec.gov/edgar/search/" }}
    />
  );
}
