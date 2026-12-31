import type { Metadata } from "next";
import MonthlyLinesCard, { type MonthSeries } from "@/components/MonthlyLinesCard";
import RankedBarsCard, { type RankedRow } from "@/components/RankedBarsCard";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import { type PaymentsData, quarterLabel, quarterStart, yearAgo } from "@/lib/payments";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Payments — Market Intelligence — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

const COLORS: Record<string, string> = {
  PYPL: "var(--chart-1)",
  XYZ: "var(--chart-2)",
  AFRM: "var(--chart-3)",
  TOST: "var(--chart-4)",
  MQ: "var(--chart-5)",
  FLYW: "var(--chart-6)",
  PAYO: "var(--chart-7)",
  RELY: "var(--chart-8)",
};
// Block's revenue includes Cash App and bitcoin sales, so dividing it by Square's
// payment volume does not give a take rate.
const NO_TAKE_RATE = new Set(["XYZ"]);

const usd = (bn: number) => (bn >= 1000 ? `$${(bn / 1000).toFixed(2)}T` : `$${bn.toFixed(bn >= 100 ? 0 : 1)}B`);
const signed = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(1)}%`;
const rate = (v: number) => `${v.toFixed(v < 1 ? 2 : 1)}%`;
const bp = (v: number) => `${v > 0 ? "+" : ""}${Math.round(v * 100)} bp`;

const SOURCE = { label: "Company earnings releases and filings, SEC EDGAR", href: "https://www.sec.gov/edgar/search/" };
const VOLUME_FRAMEWORK = (data: PaymentsData) =>
  `Each company's own volume measure, read from its quarterly earnings release on SEC EDGAR: ${Object.values(data.companies)
    .map((c) => `${c.name}, ${c.metric.toLowerCase()}`)
    .join("; ")}. The measures differ, so compare growth rather than size across companies.`;
const CHECKS =
  "Each figure is checked against the year-on-year growth the release states, allowing for rounding; quarters that disagree are left out. Volume is not adjusted for currency.";

function Unavailable() {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the payments data right now. Please check back shortly.
    </p>
  );
}

function latestQuarter(data: PaymentsData): string | null {
  const all = Object.values(data.companies).flatMap((c) => Object.keys(c.quarters));
  return all.length ? all.sort()[all.length - 1] : null;
}

/** Year-on-year growth worked out from the volumes, by quarter start month. */
function growthSeries(data: PaymentsData): MonthSeries[] {
  return Object.entries(data.companies).map(([ticker, c]) => {
    const points: Record<string, number> = {};
    for (const [q, v] of Object.entries(c.quarters)) {
      const before = c.quarters[yearAgo(q)];
      if (before) points[quarterStart(q)] = (v.volume_usd_bn / before.volume_usd_bn - 1) * 100;
    }
    return { name: c.name, color: COLORS[ticker] ?? "var(--ink-4)", data: points };
  });
}

function VolumeGrowth({ data }: { data: PaymentsData }) {
  const series = growthSeries(data).filter((s) => Object.keys(s.data).length >= 4);
  const latest = latestQuarter(data);
  if (series.length < 4 || !latest) return <Unavailable />;
  const key = quarterStart(latest);
  const ranked = series.filter((s) => s.data[key] !== undefined).sort((a, b) => b.data[key] - a.data[key]);
  const [fastest, slowest] = [ranked[0], ranked[ranked.length - 1]];

  return (
    <MonthlyLinesCard
      title="How fast payment volume is growing"
      what={`In ${quarterLabel(latest)}, ${fastest.name}'s volume grew fastest, ${signed(fastest.data[key])} on a year earlier, and ${slowest.name}'s slowest, ${signed(
        slowest.data[key],
      )}.`}
      unitLabel="Payment volume, change on the same quarter a year earlier, %"
      unit="percent"
      period="quarter"
      series={series}
      notes={chartNotes(
        [
          "Volume growth is the clearest read on market share: card spending grows by high single digits a year, judging by Visa's payments volume, so faster growth means a company is taking share.",
          "Cross-border and specialist payments (education, remittances, business payments) are growing faster than general checkout.",
          "Growth from the largest platforms slows as they get bigger, so a re-acceleration at a large company is more significant than the same rate at a small one.",
        ],
        [
          "Watch the largest platform's growth against consumer spending: falling behind would mean losing share to newer wallets and checkouts.",
          "Watch buy now, pay later volume for signs of credit stress, which would show first in slower growth and higher losses.",
          "The narrative of fast-growing specialists weakens if their growth converges on the market rate.",
        ],
        [VOLUME_FRAMEWORK(data), "Growth is worked out from the reported volumes, not taken from the releases.", CHECKS],
      )}
      source={SOURCE}
    />
  );
}

function VolumeRanking({ data }: { data: PaymentsData }) {
  const latest = latestQuarter(data);
  if (!latest) return <Unavailable />;
  const rows: RankedRow[] = Object.entries(data.companies)
    .filter(([, c]) => c.quarters[latest])
    .map(([, c]) => {
      const now = c.quarters[latest];
      const before = c.quarters[yearAgo(latest)];
      return {
        name: c.name,
        value: now.volume_usd_bn,
        label: usd(now.volume_usd_bn),
        details: [
          ["Measure", c.metric],
          ["Business", c.kind],
          ["Change on a year earlier", before ? signed((now.volume_usd_bn / before.volume_usd_bn - 1) * 100) : "n/a"],
        ] as [string, string][],
      };
    })
    .sort((a, b) => b.value - a.value);
  if (rows.length < 5) return <Unavailable />;
  const [top, second] = rows;

  return (
    <RankedBarsCard
      title="Payment volume by company"
      what={`${top.name} processed ${top.label} in ${quarterLabel(latest)}, ${(top.value / second.value).toFixed(1)} times ${second.name}, the next largest here.`}
      unitLabel={`Payment volume in ${quarterLabel(latest)}, US$ (hover for the measure and growth)`}
      rows={rows}
      notes={chartNotes(
        [
          "Scale matters in payments: fixed costs for risk, compliance and network connections are spread across more volume, so larger processors can charge less and still earn more.",
          "The companies here make money in different ways, from a few basis points for issuing cards to several percent for lending at checkout, so volume alone does not show which is most valuable.",
          "The card networks, Visa and Mastercard, process far more than any company here but report only growth rates in their earnings releases, so they are not shown.",
        ],
        [
          "Watch the gap between the largest platform and the rest: newer platforms closing it would signal a shift in where consumers and merchants pay.",
          "Watch for acquisitions, which change these rankings overnight.",
          "The scale narrative weakens if the largest platforms have to cut prices to keep growing, which shows in their take rates.",
        ],
        [VOLUME_FRAMEWORK(data), CHECKS],
      )}
      source={SOURCE}
    />
  );
}

function TakeRates({ data }: { data: PaymentsData }) {
  const latest = latestQuarter(data);
  if (!latest) return <Unavailable />;
  const rows: RankedRow[] = Object.entries(data.companies)
    .filter(([ticker, c]) => !NO_TAKE_RATE.has(ticker) && c.quarters[latest]?.take_rate_pct != null)
    .map(([, c]) => {
      const now = c.quarters[latest].take_rate_pct as number;
      const before = c.quarters[yearAgo(latest)]?.take_rate_pct ?? null;
      return {
        name: c.name,
        value: now,
        label: rate(now),
        details: [
          ["Business", c.kind],
          ["Revenue in the quarter", usd(c.quarters[latest].revenue_usd_bn as number)],
          ["Change on a year earlier", before !== null ? bp(now - before) : "n/a"],
        ] as [string, string][],
      };
    })
    .sort((a, b) => b.value - a.value);
  if (rows.length < 5) return <Unavailable />;
  const [high] = rows;
  const low = rows[rows.length - 1];

  return (
    <RankedBarsCard
      title="Take rates: revenue per dollar processed"
      what={`In ${quarterLabel(latest)}, ${high.name} earned ${high.label} of the volume it processed as revenue and ${low.name} ${low.label}.`}
      unitLabel={`Revenue as a share of payment volume, ${quarterLabel(latest)}, % (hover for change on a year earlier)`}
      rows={rows}
      notes={chartNotes(
        [
          "The take rate shows each business model's economics: lenders at checkout earn interest and merchant fees, cross-border specialists earn on currency conversion, and card-issuing platforms earn a sliver of each transaction.",
          "A falling take rate is not always bad: it can mean a company is winning large, low-margin customers whose volume makes up for the lower rate.",
          "Revenue here is total revenue, so it includes interest income and subscriptions where companies earn them.",
        ],
        [
          "Watch take rates against volume growth: rising volume with a falling take rate is a price war; both rising is pricing power.",
          "Watch cross-border take rates as stablecoins and instant payment systems lower the cost of moving money abroad.",
          "The narrative of payments as a high-margin business weakens if take rates keep falling across the board.",
        ],
        [
          "Take rate: total revenue for the quarter from the company's SEC filings, divided by its payment volume. A company's last financial quarter is its annual revenue less its first three quarters.",
          "Block is left out because its revenue includes Cash App and bitcoin sales, which are not part of Square's payment volume.",
          "Volume measures differ between companies, so take rates are best compared over time for each company.",
        ],
      )}
      source={SOURCE}
    />
  );
}

function TakeRateTrend({ data }: { data: PaymentsData }) {
  const series: MonthSeries[] = Object.entries(data.companies)
    .filter(([ticker]) => !NO_TAKE_RATE.has(ticker))
    .map(([ticker, c]) => ({
      name: c.name,
      color: COLORS[ticker] ?? "var(--ink-4)",
      data: Object.fromEntries(
        Object.entries(c.quarters)
          .filter(([, q]) => q.take_rate_pct !== null)
          .map(([q, v]) => [quarterStart(q), v.take_rate_pct as number]),
      ),
    }))
    .filter((s) => Object.keys(s.data).length >= 4);
  const latest = latestQuarter(data);
  if (series.length < 4 || !latest) return <Unavailable />;
  const changes = Object.entries(data.companies)
    .filter(([ticker, c]) => !NO_TAKE_RATE.has(ticker) && c.quarters[latest]?.take_rate_pct != null && c.quarters[yearAgo(latest)]?.take_rate_pct != null)
    .map(([, c]) => ({ name: c.name, change: (c.quarters[latest].take_rate_pct as number) - (c.quarters[yearAgo(latest)].take_rate_pct as number) }));
  const falling = changes.filter((c) => c.change < 0).length;

  return (
    <MonthlyLinesCard
      title="Take rates over time"
      what={`${falling} of the ${changes.length} companies earned less revenue per dollar processed in ${quarterLabel(latest)} than a year earlier.`}
      unitLabel="Revenue as a share of payment volume each quarter, %"
      unit="percent"
      period="quarter"
      series={series}
      notes={chartNotes(
        [
          "Take rates drifting down across most companies is the long-run pattern in payments: competition and larger customers push prices down, and growth has to come from volume.",
          "Seasonal businesses swing within the year; Flywire's take rate dips each third quarter, when large tuition payments arrive.",
          "A company holding its take rate while growing volume quickly is the strongest combination.",
        ],
        [
          "Watch whether declines are steady or speed up, which would point to a price war.",
          "Watch value-added services (lending, software, fraud tools) that companies add to defend their rates.",
          "The narrative weakens if a company's volume growth slows while its take rate keeps falling.",
        ],
        [
          "Total revenue for each quarter divided by payment volume, from SEC filings and earnings releases.",
          "Block is left out because its revenue includes Cash App and bitcoin sales.",
        ],
      )}
      source={SOURCE}
    />
  );
}

export default async function PaymentsPage() {
  const data = await fetchSignalMetadata<PaymentsData>("payments_volume");

  return (
    <section>
      <h1 className="text-4xl mb-2" style={serif}>
        Payments
      </h1>
      <p className="text-sm text-ink-3 mb-10">Payment volume and take rates across wallets, merchant acquiring, lending at checkout and cross-border payments.</p>

      <h2 id="volume" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Volume
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        {data ? (
          <>
            <VolumeGrowth data={data} />
            <VolumeRanking data={data} />
          </>
        ) : (
          <Unavailable />
        )}
      </div>

      <h2 id="take-rates" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Take Rates
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        {data ? (
          <>
            <TakeRates data={data} />
            <TakeRateTrend data={data} />
          </>
        ) : (
          <Unavailable />
        )}
      </div>
    </section>
  );
}
