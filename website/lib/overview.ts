import type { Erc8004Data } from "./agentic";
import type { DataCenterConstructionData, HyperscalerCashFlowData } from "./cashFlow";
import type { StablecoinSupplyData } from "./deglobalisation";
import { fetchLatestSignals, fetchSignalMetadata, formatBps, formatPct } from "./market";
import { quarterLabel, yearBefore } from "./quarters";
import type { JaraData } from "./robotics";
import { chartHref, sectionHref } from "./sectors/views";
import type { TokenizationData } from "./tokenization";

/** One headline figure on the Market Intelligence overview. */
export type Signal = {
  theme: string;
  label: string;
  value: string;
  /** One line of context, such as the change on a year earlier. */
  context: string;
  /** What period the figure covers, such as "Q3 2026" or "31 Dec 2026". */
  period: string;
  href: string;
  /** Sign of the move, for colour: 1 up, -1 down, 0 neutral. */
  direction: number;
  /** Sector overviews that show it. */
  sectors: string[];
};

const chart = (dashboard: string, title: string) => chartHref(dashboard, title);
const usdBn = (bn: number) =>
  `${bn < 0 ? "−" : ""}$${Math.abs(bn) >= 1000 ? `${(Math.abs(bn) / 1000).toFixed(2)}T` : `${Math.abs(bn).toFixed(1)}B`}`;
const signed = (pct: number) => `${pct > 0 ? "+" : pct < 0 ? "−" : ""}${Math.abs(pct).toFixed(0)}%`;
const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const month = (ym: string) =>
  new Date(`${ym}-01T00:00:00Z`).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });
const compact = (n: number) =>
  n >= 1e6 ? `${(n / 1e6).toFixed(2)}M` : n >= 1e3 ? `${Math.round(n / 1e3)}k` : String(n);

/** Each builder returns null when its data is missing, so one gap leaves the rest standing. */
const safely = <T>(build: () => T | null): T | null => {
  try {
    return build();
  } catch {
    return null;
  }
};

export async function fetchOverviewSignals(): Promise<Signal[]> {
  const [latest, fcf, construction, supply, tokenized, agents, jara] = await Promise.all([
    fetchLatestSignals(),
    fetchSignalMetadata<HyperscalerCashFlowData>("hyperscaler_free_cash_flow"),
    fetchSignalMetadata<DataCenterConstructionData>("us_data_center_construction"),
    fetchSignalMetadata<StablecoinSupplyData>("stablecoin_supply"),
    fetchSignalMetadata<TokenizationData>("tokenized_assets"),
    fetchSignalMetadata<Erc8004Data>("erc8004_agents"),
    fetchSignalMetadata<JaraData>("jara_robot_statistics"),
  ]);

  const signals: (Signal | null)[] = [
    safely(() => {
      const s = latest.hyperscaler_capex_growth_yoy_agg;
      if (!s || s.value === null) return null;
      return {
        theme: "AI infrastructure",
        sectors: ["ai"],
        label: "Hyperscaler capex, year on year",
        value: formatPct(s.value),
        context: "Microsoft, Amazon, Alphabet and Meta combined",
        period: quarterLabel(s.date),
        href: chart("ai", "Capex as a share of revenue"),
        direction: Math.sign(s.value),
      };
    }),
    safely(() => {
      if (!fcf) return null;
      const quarters = Object.keys(fcf.total).sort();
      const q = quarters[quarters.length - 1];
      const now = fcf.total[q].fcf;
      const before = fcf.total[yearBefore(q)]?.fcf;
      return {
        theme: "AI infrastructure",
        sectors: ["ai"],
        label: "Hyperscaler free cash flow",
        value: usdBn(now),
        context: before === undefined ? "Five hyperscalers combined" : `Against ${usdBn(before)} a year earlier`,
        period: quarterLabel(q),
        href: chart("ai", "Hyperscaler free cash flow"),
        direction: Math.sign(now),
      };
    }),
    safely(() => {
      if (!construction) return null;
      const m = construction.latest_month;
      const now = construction.months[m].data_centers;
      const before = construction.months[`${Number(m.slice(0, 4)) - 1}${m.slice(4)}`]?.data_centers;
      const growth = before ? (now / before - 1) * 100 : null;
      return {
        theme: "AI infrastructure",
        sectors: ["ai"],
        label: "US data centre construction",
        value: `${usdBn(now)}/yr`,
        context: growth === null ? "Annual rate" : `${signed(growth)} on a year earlier`,
        period: month(m),
        href: chart("ai", "US data centre construction spending"),
        direction: growth === null ? 0 : Math.sign(growth),
      };
    }),
    safely(() => {
      const s = latest.yield_curve_2s10s;
      if (!s || s.value === null) return null;
      return {
        theme: "Macro",
        sectors: ["macro"],
        label: "US 10Y–2Y yield curve",
        value: formatBps(s.value),
        context: s.value >= 0 ? "Positive: long yields above short" : "Inverted: short yields above long",
        period: day(s.date),
        href: sectionHref("macro", "yields"),
        direction: Math.sign(s.value),
      };
    }),
    safely(() => {
      if (!supply) return null;
      const months = Object.keys(supply.months).sort();
      const m = months[months.length - 1];
      const yearAgo = supply.months[`${Number(m.slice(0, 4)) - 1}${m.slice(4)}`];
      const before = yearAgo ? Object.values(yearAgo).reduce((a, b) => a + b, 0) : null;
      const growth = before ? (supply.latest_total / before - 1) * 100 : null;
      return {
        theme: "Stablecoins",
        sectors: ["stablecoins", "payments"],
        label: "Stablecoins in circulation",
        value: usdBn(supply.latest_total),
        context: growth === null ? "All currencies" : `${signed(growth)} on a year earlier`,
        period: day(supply.latest_day),
        href: chart("stablecoins", "Stablecoins in circulation"),
        direction: growth === null ? 0 : Math.sign(growth),
      };
    }),
    safely(() => {
      if (!tokenized) return null;
      return {
        theme: "Tokenization",
        sectors: ["tokenization"],
        label: "Tokenized real-world assets",
        value: usdBn(tokenized.total_usd_bn),
        context: `${tokenized.token_count.toLocaleString("en-US")} tokens tracked`,
        period: day(tokenized.as_of),
        href: chart("tokenization", "Tokenized assets on-chain"),
        direction: 0,
      };
    }),
    safely(() => {
      if (!agents) return null;
      return {
        theme: "Agentic economy",
        sectors: ["ai", "crypto"],
        label: "AI agents registered on-chain",
        value: compact(agents.agents),
        context: `${agents.new_agents.toLocaleString("en-US")} added in the last day`,
        period: day(agents.as_of),
        href: chart("ai", "AI agents registered on-chain"),
        direction: Math.sign(agents.new_agents),
      };
    }),
    safely(() => {
      if (!jara) return null;
      const q = jara.latest;
      const now = jara.quarters[q].orders_units;
      const before = jara.quarters[`${Number(q.slice(0, 4)) - 1}${q.slice(4)}`]?.orders_units;
      if (!before) return null;
      const growth = (now / before - 1) * 100;
      return {
        theme: "Physical AI",
        sectors: ["robotics"],
        label: "Japanese robot orders, year on year",
        value: formatPct(growth),
        context: `${now.toLocaleString("en-US")} robots ordered`,
        period: `${q.slice(5)} ${q.slice(0, 4)}`,
        href: chart("robotics", "Japanese robot orders and production"),
        direction: Math.sign(growth),
      };
    }),
  ];
  return signals.filter((s): s is Signal => s !== null);
}

/** A cross-sector narrative and the charts that test it. */
export type Narrative = {
  title: string;
  thesis: string;
  watch: string;
  dashboards: { name: string; href: string }[];
  charts: { title: string; href: string }[];
};

const dash = (slug: string, name: string) => ({ name, href: `/dashboards/${slug}` });
const link = (dashboard: string, title: string) => ({ title, href: chart(dashboard, title) });

export const narratives: Narrative[] = [
  {
    title: "The AI infrastructure cycle",
    thesis:
      "The largest tech companies are now spending more on data centres, chips and power than their operations bring in. The question is how long revenue takes to catch up with the build-out.",
    watch: "Capex guidance each earnings season, free cash flow, and whether construction and power demand keep rising.",
    dashboards: [dash("ai", "AI"), dash("macro", "Macro")],
    charts: [
      link("ai", "Hyperscaler free cash flow"),
      link("ai", "Capex as a share of revenue"),
      link("ai", "US data centre construction spending"),
      link("ai", "Energy needed for AI"),
    ],
  },
  {
    title: "The agentic economy",
    thesis:
      "AI is moving from answering questions to carrying out tasks: calling software, holding identities on-chain and paying per request. Most of the data still measures what is being built, not finished work.",
    watch: "Whether paid calls and on-chain activity grow with the number of agents and tools, or lag far behind them.",
    dashboards: [dash("ai", "AI"), dash("crypto", "Crypto"), dash("stablecoins", "Stablecoins"), dash("payments", "Payments")],
    charts: [
      link("ai", "How much of the work Claude does on its own"),
      link("ai", "MCP servers in the official registry"),
      link("ai", "Paid APIs for agents: x402 calls"),
      link("crypto", "Crypto AI inference: tokens served each day"),
    ],
  },
  {
    title: "Financial infrastructure convergence",
    thesis:
      "Stablecoin issuers, tokenized funds, payment companies and brokerages are competing to hold and move the same money. On-chain dollars and tokenized Treasuries show how much settlement is shifting.",
    watch: "Stablecoin supply against interest rates, tokenized fund growth beyond a few products, and payment take rates.",
    dashboards: [
      dash("stablecoins", "Stablecoins"),
      dash("tokenization", "Tokenization"),
      dash("payments", "Payments"),
      dash("fintech", "Fintech"),
    ],
    charts: [
      link("stablecoins", "Stablecoins in circulation"),
      link("tokenization", "Tokenized assets on-chain"),
      link("payments", "Take rates: revenue per dollar processed"),
      link("fintech", "Revenue growth: brokers and crypto exchanges"),
    ],
  },
  {
    title: "Physical AI and automation",
    thesis:
      "Robot orders are an early read on factory investment and on whether AI is moving into machines. Japan's makers report orders before production and exports follow.",
    watch: "Orders against production, where robots are exported, and margins at the companies making them.",
    dashboards: [dash("robotics", "Robotics"), dash("macro", "Macro")],
    charts: [
      link("robotics", "Japanese robot orders and production"),
      link("robotics", "Who exports industrial robots"),
      link("robotics", "Margins at US robotics companies"),
      link("macro", "US spending on building factories"),
    ],
  },
];
