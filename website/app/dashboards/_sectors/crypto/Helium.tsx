import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import { formatMonth } from "@/lib/format";
import { chartNotes } from "@/lib/notes";

// Helium Mobile from Helium's own public Iceberg tables.
// market-terminal/app/ingestion/helium_network.py.

type Day = {
  burn_usd?: number;
  data_tb?: number;
  payers?: number;
  hotspots_carrying_data?: number;
  reward_hnt?: number;
  reward_usd?: number | null;
};
type Month = {
  month: string;
  days: number;
  burn_usd: number | null;
  data_tb: number | null;
  reward_hnt: number | null;
  reward_usd: number | null;
  complete: boolean;
};
export type HeliumNetworkData = {
  as_of: string;
  daily: Record<string, Day>;
  monthly: Month[];
  last_365d: { burn_usd: number; reward_hnt: number; reward_usd: number | null; data_tb: number; days: number };
  active_hotspots: Record<string, number>;
  active_hotspots_month_end: Record<string, number>;
  source: string;
};

const BURN = "var(--chart-3)";
const REWARDS = "var(--ink-4)";
const DATA = "var(--chart-5)";
const SOURCE = { label: "Helium Mobile network data", href: "https://docs.helium.com/network-data/mobile-network-data/" };
const usd = (v: number) => (v >= 1e6 ? `$${(v / 1e6).toFixed(2)}M` : `$${Math.round(v / 1e3)}K`);
const daysIn = (m: string) => new Date(Date.UTC(Number(m.slice(0, 4)), Number(m.slice(5)), 0)).getUTCDate();

function Unavailable() {
  return <p className="card p-6 text-sm text-ink-3">The Helium network data arrives with the next daily update. Please check back shortly.</p>;
}

/** Complete months with a reading for every day. */
function fullMonths(data: HeliumNetworkData) {
  return data.monthly.filter((m) => m.complete && m.days === daysIn(m.month)).slice(-24);
}

export function HeliumBurnVsRewards({ data }: { data: HeliumNetworkData | null }) {
  const months = data ? fullMonths(data).filter((m) => m.burn_usd !== null) : [];
  if (!data || months.length < 4) return <Unavailable />;
  const last = months.at(-1)!;
  const priced = months.filter((m) => m.reward_usd !== null);
  const burn = Object.fromEntries(months.map((m) => [m.month, (m.burn_usd ?? 0) / 1e3]));
  const rewards = Object.fromEntries(priced.map((m) => [m.month, (m.reward_usd as number) / 1e3]));
  const payers = Math.max(
    ...Object.entries(data.daily)
      .filter(([d]) => d.startsWith(last.month))
      .map(([, v]) => v.payers ?? 0),
  );
  const compare =
    last.reward_usd !== null
      ? ` Hotspots were paid ${Math.round(last.reward_hnt ?? 0).toLocaleString("en-GB")} HNT for carrying that data, worth ${usd(last.reward_usd)} at each day's price, so payers covered ${Math.round(((last.burn_usd ?? 0) / last.reward_usd) * 100)}% of the data rewards.`
      : "";
  return (
    <MonthlyLinesCard
      title="Helium Mobile: what payers spend on data against what hotspots earn for it"
      what={`Payers burnt ${usd(last.burn_usd ?? 0)} of Data Credits for data carried by Helium hotspots in ${formatMonth(`${last.month}-01`)}.${compare}${
        payers === 1 ? " Every burn that month came from a single payer account." : payers > 1 ? ` The burns came from ${payers} payer accounts.` : ""
      }`}
      unitLabel="US$ thousands per month"
      unit="count"
      series={[
        { name: "Data Credits burnt by payers", color: BURN, strong: true, data: burn },
        { name: "HNT paid to hotspots for data", color: REWARDS, data: rewards },
      ]}
      notes={chartNotes(
        [
          "Helium Mobile hotspots carry phone data for mobile carriers. The carrier pays by burning Data Credits, which are fixed at US$0.00001 each, so the burn is a dollar figure with no token price in it.",
          "Hotspots are paid in HNT for the data they carry. Those rewards come mostly from new token issuance, so burn divided by rewards shows how much of the payout real usage covers.",
        ],
        ["Watch whether more payer accounts appear: one payer means the network's usage rests on one customer relationship."],
        [
          "Helium's public Iceberg tables: data_transfer.burned_sessions (Data Credits burnt) and rewards.data_transfer (HNT paid, in bones, 10^8 to an HNT), summed by UTC day and month. Rewards valued at each day's HNT price from DefiLlama; a month with an unpriced day shows no reward value. Rewards before February 2025 were paid in MOBILE and are left out. Only months with a reading for every day are drawn.",
        ],
      )}
      source={SOURCE}
    />
  );
}

export function HeliumUsage({ data }: { data: HeliumNetworkData | null }) {
  const months = data ? fullMonths(data).filter((m) => m.data_tb !== null) : [];
  if (!data || months.length < 4) return <Unavailable />;
  const last = months.at(-1)!;
  const first = months[0];
  const active = Object.entries(data.active_hotspots).sort();
  const [day, count] = active.at(-1) ?? [];
  const change = first.data_tb ? Math.round(((last.data_tb ?? 0) / first.data_tb - 1) * 100) : null;
  return (
    <MonthlyLinesCard
      title="Helium Mobile: data carried by hotspots each month"
      what={`Helium hotspots carried ${Math.round(last.data_tb ?? 0).toLocaleString("en-GB")} TB of phone data in ${formatMonth(`${last.month}-01`)}${
        change !== null && months.length > 1 ? `, ${change >= 0 ? "up" : "down"} ${Math.abs(change)}% from ${formatMonth(`${first.month}-01`)}` : ""
      }.${count && day ? ` ${count.toLocaleString("en-GB")} hotspots checked in on ${new Date(`${day}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })}.` : ""}`}
      unitLabel="terabytes per month"
      unit="count"
      series={[{ name: "Data carried (TB)", color: DATA, strong: true, data: Object.fromEntries(months.map((m) => [m.month, m.data_tb as number])) }]}
      notes={chartNotes(
        [
          "Data carried is upload plus download for the sessions that carriers paid for. It is the usage that the Data Credit burn prices.",
          "Active hotspots are those with a validated check-in (heartbeat) that day.",
        ],
        ["Watch data carried against the hotspot count: more data per hotspot means the existing network is being used more, not just growing."],
        [
          "Helium's public Iceberg tables: data_transfer.burned_sessions (bytes) and hotspots.heartbeats (distinct hotspots per UTC day). Hotspot history is kept for the last 30 days and the last day of each month only; nothing is filled in between.",
        ],
      )}
      source={SOURCE}
    />
  );
}
