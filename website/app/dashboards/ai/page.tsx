import type { Metadata } from "next";
import ChipPerformance from "./ChipPerformance";
import ChipShipments from "./ChipShipments";
import AiEnergy from "./AiEnergy";
import AlgorithmicProgress from "./AlgorithmicProgress";
import TokensPerParameter from "./TokensPerParameter";
import ReasoningEffort from "./ReasoningEffort";
import CapexIntensity from "./CapexIntensity";
import CapexGuidance from "./CapexGuidance";
import ValueChainMargins from "./ValueChainMargins";
import EuAdoption from "./EuAdoption";
import AgenticEconomy from "./AgenticEconomy";
import DataCenterCapacity from "./DataCenterCapacity";
import DataCenterConstruction from "./DataCenterConstruction";
import HyperscalerCashFlow from "./HyperscalerCashFlow";
import ModelTraining from "./ModelTraining";
import ChartNotes, { type ChartNote } from "@/components/ChartNotes";
import SignalChart, { type ChartPoint, type ChartSeries } from "@/components/SignalChart";
import { keepLastGoodPage } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "AI — Market Intelligence — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

const API_URL = process.env.MARKET_TERMINAL_API_URL;

const NAVY = "var(--accent)";

// `payoff` is where the spending has to earn its return; `watch` is what would show it.
const COMPANIES = [
  {
    ticker: "MSFT",
    name: "Microsoft",
    payoff: "Azure is the main way this spending turns into revenue, along with AI features sold inside Microsoft's software.",
    watch: "Watch Azure growth and how much of it Microsoft attributes to AI.",
  },
  {
    ticker: "AMZN",
    name: "Amazon",
    payoff: "AWS has to earn the return on the AI part. Amazon's capex also covers warehouses and delivery, so not all of it is AI.",
    watch: "Watch AWS growth and free cash flow.",
  },
  {
    ticker: "GOOGL",
    name: "Alphabet",
    payoff: "The spending serves both outside customers through Google Cloud and Google's own products, including Search.",
    watch: "Watch Google Cloud growth, and whether AI answers help or hurt Search advertising.",
  },
  {
    ticker: "META",
    name: "Meta",
    payoff: "Most of Meta's revenue is advertising, so the spending has to pay off mainly through better ad targeting and more time spent in its apps.",
    watch: "Watch ad revenue growth against management's capex guidance.",
  },
  {
    ticker: "ORCL",
    name: "Oracle",
    payoff: "Oracle is building data centres for a cloud business much smaller than its rivals', so more depends on signed contracts turning into revenue.",
    watch: "Watch debt, free cash flow, and how much of the contract backlog comes from a few customers.",
  },
] as const;

const AGG_CAPEX_SIGNAL = "hyperscaler_capex_growth_yoy_agg";
const AGG_REVENUE_SIGNAL = "hyperscaler_revenue_growth_yoy_agg";

type SignalPoint = {
  signal_name: string;
  date: string;
  value: number | null;
  metadata: Record<string, unknown>;
};

function capexSignalName(ticker: string) {
  return `capex_growth_yoy_${ticker.toLowerCase()}`;
}

function revenueSignalName(ticker: string) {
  return `revenue_growth_yoy_${ticker.toLowerCase()}`;
}

function formatGrowthPct(value: number | null): string {
  if (value === null) return "n/a";
  const sign = value >= 0 ? "+" : "";
  return `${sign}${value.toFixed(1)}%`;
}

async function fetchJsonArray(path: string): Promise<SignalPoint[]> {
  const res = await fetch(`${API_URL}${path}`, { next: { revalidate: 3600 } });
  // A signal the API does not have is empty, not an error.
  if (res.status === 404) return [];
  if (!res.ok) {
    throw new Error(`Request to ${path} failed with status ${res.status}`);
  }
  return res.json();
}

async function fetchLatestSignals(): Promise<Record<string, SignalPoint>> {
  const rows = await fetchJsonArray("/signals/latest");
  return Object.fromEntries(rows.map((r) => [r.signal_name, r]));
}

async function fetchCapexHistory(ticker: string): Promise<ChartPoint[]> {
  const rows = await fetchJsonArray(`/signals/${capexSignalName(ticker)}`);
  return rows
    .filter((r): r is SignalPoint & { value: number } => r.value !== null)
    .map((r) => {
      const meta = r.metadata as { current_value?: number };
      const altValue =
        typeof meta.current_value === "number" ? meta.current_value / 1e9 : undefined;
      return { date: r.date, value: r.value, altValue };
    });
}

type Company = (typeof COMPANIES)[number];

type Quarter = { current: number; prior: number; end: string };

function quarter(point: SignalPoint | undefined): Quarter | null {
  const meta = point?.metadata as
    | { current_value?: number; prior_year_value?: number }
    | undefined;
  if (!point || !meta?.current_value || !meta.prior_year_value) return null;
  return { current: meta.current_value, prior: meta.prior_year_value, end: point.date };
}

function buildCommentary(
  company: Company,
  capexPoint: SignalPoint | undefined,
  revenuePoint: SignalPoint | undefined,
): { what: string | null; notes: ChartNote[] } {
  const capex = quarter(capexPoint);
  const revenue = quarter(revenuePoint);
  const soWhat: string[] = [];
  let what: string | null = null;

  // Only compare the two when they cover the same quarter.
  if (capex && revenue && capex.end === revenue.end) {
    const share = (capex.current / revenue.current) * 100;
    const priorShare = (capex.prior / revenue.prior) * 100;
    what = `${company.name} spent $${(capex.current / 1e9).toFixed(1)}B on capex in the latest quarter, equal to ${share.toFixed(0)}% of revenue, compared with ${priorShare.toFixed(0)}% a year earlier.`;

    if (share > 100) {
      soWhat.push(
        "Capex was larger than revenue for the quarter, so the build-out has to be paid for partly from cash reserves, borrowing or customer prepayments.",
      );
    } else if (share > priorShare) {
      soWhat.push(
        "Capex is growing faster than revenue. Depreciation on that spending will weigh on margins in later years unless revenue catches up.",
      );
    } else {
      soWhat.push("Revenue is growing at least as fast as capex, so the spending is taking no larger a share of sales than a year ago.");
    }
  } else if (capex) {
    what = `${company.name} spent $${(capex.current / 1e9).toFixed(1)}B on capex in the latest quarter.`;
  }
  soWhat.push(company.payoff);

  return {
    what,
    notes: chartNotes(
      soWhat,
      [
        company.watch,
        "The case for the spending weakens if capex keeps rising as a share of revenue while revenue growth slows.",
      ],
      [
        "Capital intensity: capex ÷ revenue. A rising share means the company is spending ahead of sales.",
        "Growth compares each quarter with the same quarter a year earlier. Capex covers the whole company, because AI spending is not reported separately.",
      ],
    ),
  };
}

export default async function AiValueChainPage() {
  let latestByName: Record<string, SignalPoint> = {};
  const capexHistoryByTicker: Record<string, ChartPoint[]> = {};
  let fetchError: string | null = null;

  try {
    latestByName = await fetchLatestSignals();
    const histories = await Promise.all(
      COMPANIES.map((c) => fetchCapexHistory(c.ticker)),
    );
    COMPANIES.forEach((c, i) => {
      capexHistoryByTicker[c.ticker] = histories[i];
    });
  } catch (err) {
    // Outside a build, keep serving the last good page instead of this message.
    keepLastGoodPage(err);
    fetchError = err instanceof Error ? err.message : "Unknown error fetching live signals.";
  }

  const aggCapex = latestByName[AGG_CAPEX_SIGNAL];
  const aggRevenue = latestByName[AGG_REVENUE_SIGNAL];

  return (
    <section>
      <h1 className="text-4xl mb-2" style={serif}>
        AI
      </h1>
      <p className="text-sm text-ink-3 mb-10">
        The race to train larger models, the chips, data centres and power it runs on, and the
        hyperscaler spending behind it.
      </p>

      <h2 id="model-training" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Model Training
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <ModelTraining />
      </div>

      <h2 id="algorithms-data" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Algorithms &amp; Data
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <AlgorithmicProgress />
        <TokensPerParameter />
      </div>

      <h2 id="reasoning" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Reasoning
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <ReasoningEffort />
      </div>

      <h2 id="semiconductors" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Semiconductors
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <ChipPerformance />
        <ChipShipments />
      </div>

      <h2 id="data-centres" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Data Centres
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <DataCenterCapacity />
        <DataCenterConstruction />
      </div>

      <h2 id="energy" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Energy
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <AiEnergy />
      </div>

      <h2 id="adoption" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Adoption
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <EuAdoption />
      </div>

      <h2 id="agentic-economy" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Agentic Economy
      </h2>
      <p className="text-sm text-ink-2 leading-relaxed mb-6 max-w-xl">
        AI is moving from answering prompts to carrying out tasks, calling software and paying
        for what it uses. These charts track what that takes: how much work people hand to AI,
        the tools agents can connect to, their on-chain identities and the payments they make.
        Most of it measures supply and early use, not finished work.
      </p>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <AgenticEconomy />
      </div>

      <h2 id="hyperscaler-capex" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Hyperscaler Capex
      </h2>

      <p className="text-sm text-ink-2 leading-relaxed mb-12 max-w-xl">
        Combined AI infrastructure capital expenditure across the four largest
        US hyperscalers (Microsoft, Amazon, Google, Meta), compared
        year-over-year. Oracle tracked separately given its different scale
        and fiscal calendar.
      </p>

      {fetchError ? (
        <div className="border border-dashed border-line px-8 py-12 text-center">
          <p className="text-sm text-ink-4">
            Unable to load live signals right now. Please check back shortly.
          </p>
        </div>
      ) : (
        <>
          {/* HEADLINE AGGREGATES */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 mb-12">
            <div className="border border-line p-6">
              <h2 className="text-sm font-medium text-accent uppercase tracking-wide mb-3">
                Hyperscaler Capex Growth (YoY)
              </h2>
              <p className="text-4xl" style={serif}>
                {formatGrowthPct(aggCapex?.value ?? null)}
              </p>
              <p className="text-xs text-ink-4 mt-2">
                {aggCapex ? `As of ${aggCapex.date}` : "No data available"}
              </p>
            </div>

            <div className="border border-line p-6">
              <h2 className="text-sm font-medium text-accent uppercase tracking-wide mb-3">
                Hyperscaler Revenue Growth (YoY)
              </h2>
              <p className="text-4xl" style={serif}>
                {formatGrowthPct(aggRevenue?.value ?? null)}
              </p>
              <p className="text-xs text-ink-4 mt-2">
                {aggRevenue ? `As of ${aggRevenue.date}` : "No data available"}
              </p>
            </div>
          </div>

          {/* CAPEX INTENSITY AND MARGINS */}
          <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
            <CapexIntensity />
            <ValueChainMargins />
          </div>

          {/* GUIDANCE AGAINST SPENDING */}
          <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
            <CapexGuidance />
            <HyperscalerCashFlow />
          </div>

          {/* PER-COMPANY CARDS */}
          <div className="space-y-8">
            {COMPANIES.map((company) => {
              const { ticker, name } = company;
              const revenuePoint = latestByName[revenueSignalName(ticker)];
              const capexPoint = latestByName[capexSignalName(ticker)];
              const asOfDate = capexPoint?.date ?? revenuePoint?.date;
              const history = capexHistoryByTicker[ticker] ?? [];

              const { what, notes } = buildCommentary(company, capexPoint, revenuePoint);

              const series: ChartSeries[] = [
                { label: `${ticker} Capex`, color: NAVY, data: history },
              ];

              return (
                <div key={ticker} className="border border-line p-6">
                  <div className="flex items-start justify-between gap-4 mb-4">
                    <div>
                      <h3 className="text-sm font-medium mb-2">
                        {name} <span className="text-ink-4">({ticker})</span>
                      </h3>
                      <div className="flex gap-8">
                        <div>
                          <p className="text-xs text-ink-4 mb-1">Revenue YoY</p>
                          <p className="text-2xl" style={serif}>
                            {formatGrowthPct(revenuePoint?.value ?? null)}
                          </p>
                        </div>
                        <div>
                          <p className="text-xs text-ink-4 mb-1">Capex YoY</p>
                          <p className="text-2xl" style={serif}>
                            {formatGrowthPct(capexPoint?.value ?? null)}
                          </p>
                        </div>
                      </div>
                    </div>
                    <span className="text-xs text-ink-4 whitespace-nowrap pt-0.5">
                      {asOfDate ?? "n/a"}
                    </span>
                  </div>

                  {what && <p className="text-sm text-ink-2 leading-relaxed mb-4">{what}</p>}

                  <ChartNotes notes={notes}>
                    <p className="text-xs text-ink-4 mb-3">Capex growth (YoY), trailing history</p>

                    {history.length > 1 ? (
                      <SignalChart
                        series={series}
                        unit="%"
                        altUnit="$B"
                        primaryModeLabel="Growth %"
                        altModeLabel="Raw Capex"
                        altChartType="bar"
                        enableBrush
                      />
                    ) : (
                      <p className="text-xs text-ink-4">Not enough history to chart yet.</p>
                    )}
                  </ChartNotes>

                  <p className="text-xs text-ink-3 mt-5">
                    Source:{" "}
                    <a className="underline" href="https://www.sec.gov/edgar/search/">
                      Company 10-Q and 10-K filings, SEC EDGAR
                    </a>
                  </p>
                </div>
              );
            })}
          </div>
        </>
      )}
    </section>
  );
}
