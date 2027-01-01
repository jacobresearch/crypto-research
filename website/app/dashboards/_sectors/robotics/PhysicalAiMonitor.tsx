import CardFrame from "@/components/CardFrame";
import { chartNotes } from "@/lib/notes";
import type { DepinMarketsData } from "../crypto/Depin";
import type { HeliumNetworkData } from "../crypto/Helium";
import type { DepinData } from "./DecentralisedRobotics";

// Where crypto networks sit in the physical AI stack, and whether paying customers show up.
// Built only from data collected elsewhere: depin_markets, depin_robotics, helium_network,
// akash_gpu_network. A network with no measured customer payments says so; nothing is estimated.

type AkashDay = { date: string; spend_usd: number | null };
export type AkashSpendData = { as_of: string; daily: AkashDay[] };

type Row = {
  role: string;
  name: string;
  symbol: string;
  paid: number | null;
  rewards: number | null;
  window: string;
  marketCap: number | null;
  evidence: string;
};

const ROLES: { role: string; symbols: string[] }[] = [
  { role: "Real-world data collection", symbols: ["NATIX", "KLED", "GRASS", "SLC"] },
  { role: "Positioning and spatial maps", symbols: ["GEOD", "AUKI"] },
  { role: "Model training and inference", symbols: ["AKT", "IO"] },
  { role: "Machine connectivity", symbols: ["HNT"] },
];

const money = (v: number | null) =>
  v === null ? "—" : v >= 1e9 ? `$${(v / 1e9).toFixed(2)}B` : v >= 1e6 ? `$${(v / 1e6).toFixed(v >= 1e8 ? 0 : 2)}M` : `$${Math.round(v / 1e3)}K`;

function rows(
  markets: DepinMarketsData | null,
  robotics: DepinData | null,
  helium: HeliumNetworkData | null,
  akash: AkashSpendData | null,
): Row[] {
  const token = (s: string) => markets?.networks.find((n) => n.symbol.toUpperCase() === s);
  const robot = (slug: string) => robotics?.networks.find((n) => n.slug === slug);
  const akashYear = (() => {
    if (!akash?.daily.length) return null;
    const end = akash.daily.at(-1)!.date;
    const start = new Date(Date.parse(`${end}T00:00:00Z`) - 364 * 86400e3).toISOString().slice(0, 10);
    const days = akash.daily.filter((d) => d.date >= start && d.spend_usd !== null);
    return days.length >= 360 ? days.reduce((s, d) => s + (d.spend_usd ?? 0), 0) : null;
  })();
  const out: Row[] = [];
  for (const { role, symbols } of ROLES) {
    for (const symbol of symbols) {
      const t = token(symbol);
      const base = { role, symbol, name: t?.name ?? symbol, marketCap: t?.market_cap_usd ?? null };
      if (symbol === "GEOD" || symbol === "AUKI") {
        const r = robot(symbol === "GEOD" ? "geodnet" : "auki");
        out.push({ ...base, paid: r?.last_365d.fees ?? null, rewards: r?.last_365d.incentives ?? null, window: "past 365 days", evidence: "On-chain burns and reward transfers (DefiLlama)" });
      } else if (symbol === "HNT") {
        const full = helium && helium.last_365d.days >= 365;
        out.push({
          ...base,
          paid: helium ? helium.last_365d.burn_usd : null,
          rewards: helium ? helium.last_365d.reward_usd : null,
          window: helium ? (full ? "past 365 days" : `${helium.last_365d.days} days so far`) : "",
          evidence: "Helium's own public tables (Mobile data only)",
        });
      } else if (symbol === "AKT") {
        out.push({ ...base, paid: akashYear, rewards: null, window: akashYear !== null ? "past 365 days" : "", evidence: "Akash's API: customer lease spending" });
      } else {
        out.push({ ...base, paid: null, rewards: null, window: "", evidence: "Not measured yet: project disclosures only" });
      }
    }
  }
  return out;
}

export function PhysicalAiMonitor({
  markets,
  robotics,
  helium,
  akash,
}: {
  markets: DepinMarketsData | null;
  robotics: DepinData | null;
  helium: HeliumNetworkData | null;
  akash: AkashSpendData | null;
}) {
  const table = rows(markets, robotics, helium, akash);
  if (!table.some((r) => r.marketCap !== null || r.paid !== null)) {
    return <p className="card p-6 text-sm text-ink-3">The DePIN data arrives with the next daily update. Please check back shortly.</p>;
  }
  const measured = table.filter((r) => r.paid !== null);
  const value = table.reduce((s, r) => s + (r.marketCap ?? 0), 0);
  const unmeasured = table.filter((r) => r.paid === null && r.marketCap !== null);
  const unmeasuredValue = unmeasured.reduce((s, r) => s + (r.marketCap ?? 0), 0);
  return (
    <CardFrame
      title="DePIN in the physical AI stack: who pays, and how much"
      what={`Of ${table.length} crypto networks selling into physical AI, ${measured.length} have customer payments we can measure.${
        unmeasured.length && unmeasuredValue > 0
          ? ` The other ${unmeasured.length}, worth ${money(unmeasuredValue)} of the ${money(value)} total market value, show no measured payments yet, only their own announcements.`
          : ""
      }`}
      unitLabel="Customer payments and token rewards in US$, market value at the latest close"
      legend={null}
      table={table.map((r) => ({
        role: r.role,
        network: r.name,
        customer_payments_usd: r.paid,
        token_rewards_usd: r.rewards,
        window: r.window,
        market_value_usd: r.marketCap,
        evidence: r.evidence,
      }))}
      notes={chartNotes(
        [
          "The case for crypto in robotics is supplying data, positioning, compute and connectivity that robot makers buy. The test is paying customers, not devices registered or token prices.",
          "Payments divided by rewards shows how much of each network's payout real usage covers; market value divided by payments shows what the market pays for each dollar of usage.",
        ],
        ["Watch the data-collection networks: the first one with measurable customer payments would be the strongest evidence for the DePIN-as-robot-data thesis."],
        [
          "Customer payments: GEODNET and Auki fees and rewards from DefiLlama; Helium Data Credits burnt for Mobile data and HNT data-transfer rewards from Helium's own tables; Akash lease spending from its API. Market value from CoinGecko. A blank means not measured, never zero.",
        ],
      )}
      source={{ label: "DefiLlama, Helium, Akash, CoinGecko", href: "https://defillama.com/" }}
    >
      <div className="overflow-x-auto -mx-1">
        <table className="w-full text-sm tabular-nums">
          <thead>
            <tr className="text-left text-xs text-ink-3 border-b border-line">
              <th className="py-2 px-1 font-normal">Network</th>
              <th className="py-2 px-1 font-normal text-right">Customers paid</th>
              <th className="py-2 px-1 font-normal text-right">Token rewards</th>
              <th className="py-2 px-1 font-normal text-right">Paid ÷ rewards</th>
              <th className="py-2 px-1 font-normal text-right">Market value</th>
            </tr>
          </thead>
          {ROLES.map(({ role }) => (
            <tbody key={role}>
              <tr>
                <td colSpan={5} className="pt-3 pb-1 px-1 text-xs font-medium uppercase tracking-wide text-accent">
                  {role}
                </td>
              </tr>
              {table
                .filter((r) => r.role === role)
                .map((r) => (
                  <tr key={r.symbol} className="border-b border-line/60 align-top">
                    <td className="py-2 px-1">
                      <span className="text-ink">{r.name}</span>
                      <span className="block text-xs text-ink-3">{r.evidence}</span>
                    </td>
                    <td className="py-2 px-1 text-right">
                      {money(r.paid)}
                      {r.paid !== null && r.window && <span className="block text-xs text-ink-3">{r.window}</span>}
                    </td>
                    <td className="py-2 px-1 text-right">{money(r.rewards)}</td>
                    <td className="py-2 px-1 text-right">{r.paid !== null && r.rewards ? `${(r.paid / r.rewards).toFixed(1)}×` : "—"}</td>
                    <td className="py-2 px-1 text-right">{money(r.marketCap)}</td>
                  </tr>
                ))}
            </tbody>
          ))}
        </table>
      </div>
    </CardFrame>
  );
}
