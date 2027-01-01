import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import type { HyperscalerCashFlowData } from "@/lib/cashFlow";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import { quarterLabel, yearBefore } from "@/lib/quarters";

// Same colours as the other hyperscaler charts on this page.
const COLORS: Record<string, string> = {
  MSFT: "var(--chart-1)",
  AMZN: "var(--chart-4)",
  GOOGL: "var(--chart-2)",
  META: "var(--chart-3)",
  ORCL: "var(--chart-8)",
};
const usd = (v: number) => `${v < 0 ? "-" : ""}$${Math.abs(v).toFixed(1)}B`;
const pct = (v: number) => `${Math.round(v)}%`;
/** "$61.4B of free cash flow" or "a free cash flow deficit of $31.8B". */
const fcfPhrase = (v: number) => (v < 0 ? `a free cash flow deficit of $${Math.abs(v).toFixed(1)}B` : `$${v.toFixed(1)}B of free cash flow`);
const list = (items: string[]) =>
  items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;

export default async function HyperscalerCashFlow() {
  const data = await fetchSignalMetadata<HyperscalerCashFlowData>("hyperscaler_free_cash_flow");
  const quarters = Object.keys(data?.total ?? {}).sort();
  if (!data || quarters.length < 8) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the hyperscaler cash flow data right now. Please check back shortly.
      </p>
    );
  }
  const latest = quarters[quarters.length - 1];
  const now = data.total[latest];
  const before = data.total[yearBefore(latest)];
  const series = (key: "ocf" | "capex" | "fcf") => quarters.map((q) => ({ quarter: q, value: data.total[q][key] }));
  const companies = Object.entries(data.companies);
  const negative = companies.filter(([, c]) => (c.quarters[latest]?.fcf ?? 0) < 0).map(([, c]) => c.name);
  const peakFcf = quarters.reduce((a, b) => (data.total[b].fcf > data.total[a].fcf ? b : a));
  const reinvested = (now.capex / now.ocf) * 100;
  const ratios = companies
    .flatMap(([t, c]) => {
      const q = c.quarters[latest];
      return q && q.ocf > 0 ? [[t, c.name, (q.capex / q.ocf) * 100] as [string, string, number]] : [];
    })
    .sort((x, y) => y[2] - x[2]);
  const stretched = ratios[0];
  const roomiest = ratios.length > 1 ? ratios[ratios.length - 1] : undefined;

  const views: QuarterView[] = [
    {
      metric: "Free cash flow",
      unitLabel: "Operating cash flow minus capex, five hyperscalers together, US$ billions per quarter",
      unit: "usdBillions",
      series: [{ name: "Free cash flow", color: "var(--chart-1)", strong: true, data: series("fcf") }],
    },
    {
      metric: "Cash flow vs capex",
      unitLabel: "Five hyperscalers together, US$ billions per quarter",
      unit: "usdBillions",
      series: [
        { name: "Operating cash flow", color: "var(--chart-3)", strong: true, data: series("ocf") },
        { name: "Capex", color: "var(--chart-8)", strong: true, data: series("capex") },
      ],
    },
    {
      metric: "By company",
      unitLabel: "Free cash flow by company, US$ billions per quarter",
      unit: "usdBillions",
      series: companies.map(([t, c]) => ({
        name: c.name,
        color: COLORS[t] ?? "var(--ink-4)",
        data: Object.entries(c.quarters)
          .filter(([q]) => q >= quarters[0])
          .sort()
          .map(([q, v]) => ({ quarter: q, value: v.fcf })),
      })),
    },
  ];

  return (
    <QuarterlyLinesCard
      title="Hyperscaler free cash flow"
      what={`Microsoft, Amazon, Alphabet, Meta and Oracle generated ${usd(now.ocf)} of operating cash in ${quarterLabel(latest)} and spent ${usd(
        now.capex,
      )} on capex, ${pct(reinvested)} of it, leaving ${fcfPhrase(now.fcf)}${
        before ? `, against ${fcfPhrase(before.fcf).replace(/^a /, "")} a year earlier` : ""
      }.${negative.length ? ` ${list(negative)} spent more than ${negative.length === 1 ? "it" : "they"} generated.` : ""}`}
      views={views}
      notes={chartNotes(
        [
          "Free cash flow is what is left to pay dividends and buybacks or build cash once the capex bill is paid. As it shrinks, more of the AI build has to come from balance sheets and borrowing.",
          peakFcf === latest
            ? "Free cash flow is at its highest in the series: capex has not yet outgrown cash generation."
            : `Free cash flow peaked at ${usd(data.total[peakFcf].fcf)} in ${quarterLabel(peakFcf)}; capex has grown faster than operating cash since.`,
          stretched && roomiest
            ? `The companies are not equally stretched: ${stretched[1]} spent ${pct(stretched[2])} of its operating cash on capex in ${quarterLabel(latest)}, ${roomiest[1]} ${pct(roomiest[2])}.`
            : "The companies are not equally stretched relative to their cash flow.",
        ],
        [
          "Watch the share of operating cash going to capex: above 100% means free cash flow turns negative for the group.",
          "Watch bond issuance and finance leases, the two ways capex beyond cash flow gets funded.",
          "The narrative weakens for the AI build if free cash flow turns negative while revenue growth slows, since that would leave less room to keep spending.",
        ],
        [
          "Operating cash flow: net cash provided by operating activities. Capex: cash paid for property and equipment. Free cash flow: the first minus the second. All from each company's 10-Q and 10-K filings; quarters are derived from year-to-date figures where a filing reports only those.",
          "Capex here leaves out finance leases, which several of these companies use for data centres, so the true spend on buildings and equipment is higher.",
          "Microsoft's and Oracle's fiscal quarters are placed at the nearest calendar quarter end. The total covers quarters where all five have filed.",
        ],
      )}
      source={{ label: "SEC EDGAR, company 10-Q and 10-K filings", href: data.source }}
    />
  );
}
