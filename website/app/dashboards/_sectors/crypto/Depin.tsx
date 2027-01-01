import DivergingBarsCard from "@/components/DivergingBarsCard";
import StackedBarsCard from "@/components/StackedBarsCard";
import { chartNotes } from "@/lib/notes";

// DePIN tokens: value, supply still to come and price change.
// market-terminal/app/ingestion/depin_markets.py.

type DepinToken = {
  id: string;
  symbol: string;
  name: string;
  sells: string;
  sector: string;
  market_cap_usd: number | null;
  fdv_usd: number | null;
  circulating_share: number | null;
  volume_24h_usd: number | null;
  change_30d_pct: number | null;
  change_1y_pct: number | null;
};
export type DepinMarketsData = { as_of: string; source: string; networks: DepinToken[]; missing: string[] };

const usd = (v: number) => (v >= 1e9 ? `$${(v / 1e9).toFixed(2)}B` : `$${Math.round(v / 1e6)}M`);
const pct = (v: number) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(0)}%`;
const CIRCULATING = "var(--chart-3)";
const TO_COME = "var(--ink-4)";

function Unavailable() {
  return <p className="card p-6 text-sm text-ink-3">The DePIN token data arrives with the next daily update. Please check back shortly.</p>;
}

export function DepinSupply({ data }: { data: DepinMarketsData | null }) {
  const rows = (data?.networks ?? []).filter((n) => n.market_cap_usd && n.fdv_usd && n.fdv_usd >= n.market_cap_usd);
  if (!data || rows.length < 4) return <Unavailable />;
  const cap = rows.reduce((s, n) => s + n.market_cap_usd!, 0);
  const fdv = rows.reduce((s, n) => s + n.fdv_usd!, 0);
  const most = [...rows].sort((a, b) => b.fdv_usd! / b.market_cap_usd! - a.fdv_usd! / a.market_cap_usd!)[0];
  return (
    <StackedBarsCard
      title="DePIN tokens: value today and supply still to come"
      what={`The ${rows.length} networks shown are worth ${usd(cap)} at today's prices, against ${usd(fdv)} if every token that will ever exist were counted: ${Math.round((1 - cap / fdv) * 100)}% of the value is in tokens not yet released. ${most.name} has the most still to come, ${Math.round((1 - most.market_cap_usd! / most.fdv_usd!) * 100)}% of its fully diluted value.`}
      unitLabel="US$: market value of tokens in circulation, and the rest of the fully diluted value"
      rows={rows.map((n) => ({
        label: n.name,
        total: usd(n.fdv_usd!),
        parts: [
          { name: "In circulation", value: n.market_cap_usd!, color: CIRCULATING },
          { name: "Still to be released", value: n.fdv_usd! - n.market_cap_usd!, color: TO_COME },
        ],
      }))}
      labelWidth="5.5rem"
      format={usd}
      legend={
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2 mt-3">
          {[
            ["In circulation (market value)", CIRCULATING],
            ["Still to be released, at today's price", TO_COME],
          ].map(([name, color]) => (
            <li key={name} className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-sm" style={{ backgroundColor: color }} />
              {name}
            </li>
          ))}
        </ul>
      }
      notes={chartNotes(
        [
          "DePIN networks pay people in tokens to supply hardware, bandwidth or data. Tokens not yet released are mostly future rewards, so the gap between fully diluted and market value is supply the market still has to absorb.",
          "A network whose customers pay more than it issues can absorb that supply; one whose rewards run ahead of usage relies on new buyers. Of these, only GEODNET and Auki publish fees that can be checked (see Decentralised Robotics on the Robotics dashboard).",
        ],
        [
          "Watch the share in circulation rise as rewards are paid out, against each network's usage: drivers and kilometres for NATIX, data collected for Grass and Silencio, data carried for Helium.",
          "Watch token unlocks for early investors, which add supply without any usage behind it.",
        ],
        [
          "CoinGecko: market value (price × circulating supply) and fully diluted value (price × total or maximum supply), today. Still to be released = fully diluted value − market value.",
          "Networks: Helium, Grass, Silencio, Kled AI, NATIX, GEODNET, Auki, io.net and Akash, where CoinGecko gives both values.",
        ],
      )}
      source={{ label: "CoinGecko", href: data.source }}
    />
  );
}

export function DepinReturns({ data }: { data: DepinMarketsData | null }) {
  const rows = (data?.networks ?? []).filter((n) => n.change_1y_pct !== null).sort((a, b) => b.change_1y_pct! - a.change_1y_pct!);
  if (!data || rows.length < 4) return <Unavailable />;
  const up = rows.filter((n) => n.change_1y_pct! > 0);
  return (
    <DivergingBarsCard
      title="DePIN token prices over the past year"
      what={`${up.length} of ${rows.length} DePIN tokens are higher than a year ago. ${rows[0].name} did best, ${pct(rows[0].change_1y_pct!)}, and ${rows.at(-1)!.name} worst, ${pct(rows.at(-1)!.change_1y_pct!)}.`}
      unitLabel="Price change over the past 12 months, %"
      rows={rows.map((n) => ({
        name: n.name,
        value: n.change_1y_pct!,
        label: pct(n.change_1y_pct!),
        details: [
          ["Sells", n.sells],
          ...(n.change_30d_pct !== null ? ([["Past 30 days", pct(n.change_30d_pct)]] as [string, string][]) : []),
          ...(n.market_cap_usd ? ([["Market value", usd(n.market_cap_usd)]] as [string, string][]) : []),
        ],
      }))}
      clip={150}
      notes={chartNotes(
        [
          "Token prices set how much a network's rewards are worth to its operators: a falling price cuts what hardware earns, which can slow growth unless customers pay in dollars.",
        ],
        ["Watch prices against usage: a token rising without growth in paying customers is running on speculation."],
        ["CoinGecko, price change over the 12 months to today, in US$. Bars beyond ±150% are cut; labels give the full change."],
      )}
      source={{ label: "CoinGecko", href: data.source }}
    />
  );
}
