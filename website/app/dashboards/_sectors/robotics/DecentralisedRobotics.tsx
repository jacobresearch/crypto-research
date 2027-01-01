import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import RankedBarsCard from "@/components/RankedBarsCard";
import { formatMonth } from "@/lib/format";
import { chartNotes } from "@/lib/notes";

// Crypto networks that sell services to robots and machines: do customers pay for the
// token rewards that fund the hardware? market-terminal/app/ingestion/depin_robotics.py.

type Series = Record<string, number>;
export type DepinNetwork = {
  slug: string;
  name: string;
  sells: string;
  monthly: { fees: Series; revenue: Series; holders: Series; incentives: Series };
  last_365d: { fees: number; revenue: number; holders: number; incentives: number };
  market_cap_usd: number | null;
  first_day: string;
  source: string;
};
export type DepinData = { as_of: string; networks: DepinNetwork[] };

const FEES = "var(--chart-3)";
const REWARDS = "var(--ink-4)";
const usd = (v: number) => (v >= 1e6 ? `$${(v / 1e6).toFixed(v >= 1e8 ? 0 : 2)}M` : v >= 1e3 ? `$${(v / 1e3).toFixed(0)}K` : `$${Math.round(v)}`);
const ratio = (a: number, b: number) => (b > 0 ? a / b : null);

function Unavailable() {
  return <p className="card p-6 text-sm text-ink-3">The GEODNET and Auki data arrives with the next daily update. Please check back shortly.</p>;
}

/** Past year's fees against token rewards, for each network. */
export function FeesAgainstRewards({ data }: { data: DepinData | null }) {
  if (!data?.networks.length) return <Unavailable />;
  const rows = data.networks.flatMap((n) => {
    const y = n.last_365d;
    const cover = ratio(y.fees, y.incentives);
    const multiple = n.market_cap_usd && y.fees > 0 ? n.market_cap_usd / y.fees : null;
    const details: [string, string][] = [
      ["Fees ÷ rewards", cover !== null ? `${cover.toFixed(2)}×` : "n/a"],
      ["Burnt or bought back", usd(y.holders)],
      ...(multiple !== null ? ([["Market value ÷ fees", `${multiple.toFixed(0)}×`]] as [string, string][]) : []),
    ];
    return [
      { name: `${n.name} · fees paid`, value: y.fees, label: usd(y.fees), color: FEES, details },
      { name: `${n.name} · rewards issued`, value: y.incentives, label: usd(y.incentives), color: REWARDS, details },
    ];
  });
  const say = data.networks.map((n) => {
    const y = n.last_365d;
    const cover = ratio(y.fees, y.incentives);
    return cover === null
      ? `${n.name}'s customers paid ${usd(y.fees)}`
      : `${n.name}'s customers paid ${usd(y.fees)}, ${cover >= 1 ? `${cover.toFixed(1)} times` : `${Math.round(cover * 100)}% of`} the ${usd(y.incentives)} it issued in token rewards`;
  });
  return (
    <RankedBarsCard
      title="Do customers pay for the token rewards?"
      what={`Over the past year, ${say.join("; ")}.`}
      unitLabel="US$ over the past 365 days: fees customers paid, and token rewards paid to hardware operators"
      rows={rows}
      legend={
        <ul className="flex flex-wrap gap-x-4 gap-y-1 mt-3 text-xs text-ink-2">
          <li className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-sm" style={{ backgroundColor: FEES }} />Fees paid by customers</li>
          <li className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-sm" style={{ backgroundColor: REWARDS }} />Token rewards issued</li>
        </ul>
      }
      notes={chartNotes(
        [
          "Decentralised networks pay people in tokens to install hardware, here GNSS base stations for GEODNET and devices for Auki's machine-perception network. The question is whether customers eventually pay more than the network issues.",
          "Fees above rewards mean usage, not new tokens, funds the network: the point where a token stops being diluted by its own incentives.",
          "Robots, drones and autonomous machines need positioning and shared maps. These networks sell that as a service, so their fees are an early read on demand from physical AI.",
        ],
        [
          "Watch whether fees keep rising after reward cuts: GEODNET halves station rewards each June, so the ratio improves on schedule; growth in fees is the part that has to be earned.",
          "Watch Auki's fees against its rewards as its network credits gain users; today the amounts are small.",
        ],
        [
          "DefiLlama's fees and token incentives for each network, in US$ at each day's price, summed over the 365 days before the latest day. GEODNET's fees are inferred from its GEOD burns (80% of fees buy back and burn GEOD). Auki's are AUKI spent on network credits, all burnt.",
          "Market value: CoinGecko, today. Market value ÷ fees compares the token's value with a year of customer payments.",
        ],
      )}
      source={{ label: "DefiLlama fees and incentives; CoinGecko", href: "https://defillama.com/protocol/geodnet" }}
    />
  );
}

/** GEODNET's monthly fees and rewards. */
export function GeodnetMonthly({ data }: { data: DepinData | null }) {
  const g = data?.networks.find((n) => n.slug === "geodnet");
  if (!data || !g) return <Unavailable />;
  const current = data.as_of.slice(0, 7);
  const months = Object.keys(g.monthly.fees).filter((m) => m < current).sort().slice(-24);
  if (months.length < 6) return <Unavailable />;
  const pick = (s: Series) => Object.fromEntries(months.map((m) => [m, (s[m] ?? 0) / 1e3]));
  const last = months.at(-1)!;
  const year = months.slice(-12);
  const above = year.filter((m) => (g.monthly.fees[m] ?? 0) > (g.monthly.incentives[m] ?? Infinity)).length;
  return (
    <MonthlyLinesCard
      title="GEODNET: fees and rewards each month"
      what={`Customers paid GEODNET ${usd(g.monthly.fees[last] ?? 0)} in ${formatMonth(`${last}-01`)}, against ${usd(g.monthly.incentives[last] ?? 0)} of GEOD issued as station rewards.${
        year.length === 12 ? ` Fees were above rewards in ${above === 12 ? "every one" : above === 0 ? "none" : above} of the last 12 months.` : ""
      }`}
      unitLabel="US$ thousands per month"
      unit="count"
      series={[
        { name: "Fees paid by customers", color: FEES, strong: true, data: pick(g.monthly.fees) },
        { name: "GEOD rewards issued", color: REWARDS, data: pick(g.monthly.incentives) },
      ]}
      notes={chartNotes(
        [
          "GEODNET sells real-time positioning corrections from a network of privately run GNSS base stations, used by drones, farm machinery, surveyors and robots.",
          "Rewards fall as GEOD's price falls and as scheduled cuts take effect; fees rise only with paying customers, so the crossing is the meaningful moment.",
        ],
        ["Watch fees after each June reward cut, and whether monthly fees keep growing once rewards stop shrinking."],
        [
          "DefiLlama: fees (inferred from GEOD burns, which are 80% of fees) and GEOD incentives transferred from the mining rewards wallet, each in US$ at the day's price, summed by month. The current month is left out until it ends.",
        ],
      )}
      source={{ label: "DefiLlama, GEODNET", href: g.source }}
    />
  );
}
