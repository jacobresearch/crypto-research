import DailyStackedBarsCard, { type DayRow } from "@/components/DailyStackedBarsCard";
import DivergingBarsCard, { type DivergingRow } from "@/components/DivergingBarsCard";
import MonthlyBarsCard from "@/components/MonthlyBarsCard";
import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import RankedBarsCard from "@/components/RankedBarsCard";
import StackedBarsCard from "@/components/StackedBarsCard";
import type {
  BitcoinNetworkData,
  HyperliquidMarketsData,
  ProtocolRevenueData,
  StrategyPnlData,
  TokenReturnsData,
} from "@/lib/cryptoNetwork";
import { formatMonth } from "@/lib/format";
import { chartNotes } from "@/lib/notes";

const signed = (v: number, digits = 1) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(digits)}`;
const pctLabel = (v: number) => `${signed(v, Math.abs(v) >= 10 ? 0 : 1)}%`.replace(/(\d)(?=(\d{3})+%)/g, "$1,");
const usdM = (v: number) => (v >= 1e9 ? `$${(v / 1e9).toFixed(2)}B` : v >= 1e6 ? `$${(v / 1e6).toFixed(v >= 1e8 ? 0 : 1)}M` : `$${Math.round(v / 1e3)}K`);
const usdB = (v: number) => `$${(v / 1e9).toFixed(1)}B`;
const monthName = (m: string) => formatMonth(`${m}-01`);
const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const price = (v: number) => `$${Math.round(v).toLocaleString("en-US")}`;

function Unavailable({ what }: { what: string }) {
  return <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">Unable to load {what} right now. Please check back shortly.</p>;
}

// ---------- Bitcoin network ----------

/** Difficulty's change over each calendar year, from the value in effect on 1 January. */
export function DifficultyYears({ data }: { data: BitcoinNetworkData | null }) {
  if (!data) return <Unavailable what="Bitcoin's mining difficulty" />;
  const starts = data.difficulty_year_start_t;
  const years = Object.keys(starts).sort();
  const rows: DivergingRow[] = [];
  for (let i = 0; i + 1 < years.length; i++) {
    const [y, next] = [years[i], years[i + 1]];
    if (Number(y) < 2015) continue; // the first years' changes run to hundreds or thousands of percent
    rows.push({ name: y, value: (starts[next] / starts[y] - 1) * 100, label: pctLabel((starts[next] / starts[y] - 1) * 100) });
  }
  const current = years[years.length - 1];
  const sinceStart = (data.latest_adjustment.difficulty_t / starts[current] - 1) * 100;
  if (data.latest_adjustment.date > `${current}-01-01`) {
    rows.push({ name: `${current} so far`, value: sinceStart, label: pctLabel(sinceStart), estimate: true });
  }
  if (rows.length < 3) return <Unavailable what="Bitcoin's mining difficulty" />;
  const last = rows.filter((r) => !r.estimate).at(-1)!;
  const y = last.name;
  // Consecutive rising years before this one, over every year on record.
  let streak = 0;
  for (let i = years.indexOf(y) - 1; i >= 0 && starts[years[i + 1]] > starts[years[i]]; i--) streak++;
  const next = String(Number(y) + 1);
  const p = data.btc_price_year_start;
  const moreBtc = (starts[y] / starts[next] - 1) * 100;
  const dollars = p[y] && p[next] ? ((starts[y] / starts[next]) * (p[next] / p[y]) - 1) * 100 : null;
  const earliest = rows[0].name;

  return (
    <DivergingBarsCard
      title="Bitcoin mining difficulty, year by year"
      what={
        <>
          Difficulty {last.value < 0 ? "fell" : "rose"} {Math.abs(last.value).toFixed(1)}% in {y}, from {starts[y].toFixed(1)} trillion to {starts[next].toFixed(1)} trillion
          {last.value < 0 && streak > 0 ? `, the first yearly fall after ${streak} years of increases` : ""}. A machine therefore earned{" "}
          {Math.abs(moreBtc).toFixed(0)}% {moreBtc >= 0 ? "more" : "less"} bitcoin a day at the end of {y} than at the start
          {dollars !== null ? `, but ${Math.abs(dollars).toFixed(0)}% ${dollars >= 0 ? "more" : "fewer"} dollars, with Bitcoin at ${price(p[next])} against ${price(p[y])}` : ""}.
        </>
      }
      unitLabel={`Change in mining difficulty over each calendar year, %, ${earliest} onwards`}
      rows={rows}
      clip={150}
      notes={chartNotes(
        [
          "Difficulty adjusts every 2,016 blocks (about two weeks) so blocks keep coming every ten minutes. It rises when more computing power joins and falls when machines switch off.",
          "A fall means some miners found mining unprofitable and stopped: the clearest sign of margin pressure across the industry, which matters for listed miners and for those moving into AI data centres.",
          "For the miners that stay on, lower difficulty means more bitcoin per machine, a partial offset to a lower Bitcoin price.",
        ],
        [
          "Watch whether difficulty keeps falling as the next halving (2028) approaches: it would mean the least efficient miners are leaving early.",
          "Watch listed miners' guidance on moving capacity to AI hosting, a reason for machines to switch off that has nothing to do with Bitcoin's price.",
          "Margin pressure eases if Bitcoin's price recovers faster than difficulty.",
        ],
        [
          "Difficulty in effect at 00:00 UTC on 1 January each year, from every adjustment since 2009 (mempool.space). Each bar is next 1 January's value over this one's, minus one.",
          "The outlined bar is this year so far, from the latest adjustment. Years before 2015 are left out of the chart, not the count of rising years: difficulty rose by hundreds or thousands of percent as mining began.",
          "Bitcoin per machine moves with 1 / difficulty (fees aside): start difficulty / end difficulty − 1. Dollars multiply that by the end price over the start price (DefiLlama, 00:00 UTC on 1 January).",
        ],
      )}
      source={{ label: "mempool.space, difficulty adjustments", href: data.sources.mempool }}
    />
  );
}

export function DifficultyHistory({ data }: { data: BitcoinNetworkData | null }) {
  if (!data) return <Unavailable what="Bitcoin's mining difficulty" />;
  const series = Object.fromEntries(Object.entries(data.difficulty_month_end_t).filter(([m]) => m >= "2017-01"));
  const months = Object.keys(series).sort();
  if (months.length < 24) return <Unavailable what="Bitcoin's mining difficulty" />;
  const peak = months.reduce((a, m) => (series[m] > series[a] ? m : a), months[0]);
  const l = data.latest_adjustment;
  return (
    <MonthlyLinesCard
      title="Bitcoin mining difficulty"
      what={`Difficulty was ${l.difficulty_t.toFixed(1)} trillion after the adjustment on ${day(l.date)}, ${Math.abs((l.difficulty_t / series[peak] - 1) * 100).toFixed(0)}% below its month-end peak of ${series[peak].toFixed(1)} trillion in ${monthName(peak)}.`}
      unitLabel="Difficulty in effect at each month's end, trillions (times harder than the first block)"
      unit="count"
      series={[{ name: "Difficulty", color: "var(--chart-2)", strong: true, data: series }]}
      notes={chartNotes(
        [
          "Difficulty tracks the computing power securing Bitcoin: the network resets it so blocks arrive every ten minutes whatever the power.",
          "Its long rise reflects cheaper, faster mining machines and the industry's growth into an institutional business. The 2021 dip is China's mining ban.",
        ],
        ["Watch for a sustained fall, which would point to miners leaving for good, rather than a temporary dip."],
        ["Difficulty in effect at each month's end, from every adjustment since 2009 (mempool.space), in trillions. The latest month uses the latest adjustment."],
      )}
      source={{ label: "mempool.space, difficulty adjustments", href: data.sources.mempool }}
    />
  );
}

/** Months with at least 28 days of data, and the year before's same months. */
function comparable(data: BitcoinNetworkData, year: number) {
  const full = (m: string) => (data.monthly[m]?.days ?? 0) >= 28;
  const months = Object.keys(data.monthly).filter((m) => m.startsWith(`${year}-`) && full(m) && full(`${year - 1}${m.slice(4)}`));
  return months.sort();
}

export function BitcoinTransactions({ data }: { data: BitcoinNetworkData | null }) {
  if (!data) return <Unavailable what="Bitcoin transactions" />;
  const months = Object.keys(data.monthly).filter((m) => data.monthly[m].days >= 28).sort().slice(-24);
  if (months.length < 12) return <Unavailable what="Bitcoin transactions" />;
  const perDay = Object.fromEntries(months.map((m) => [m, data.monthly[m].transactions / data.monthly[m].days]));
  const year = Number(months.at(-1)!.slice(0, 4)) - (months.at(-1)!.endsWith("-01") ? 1 : 0);
  const same = comparable(data, year);
  const sum = (ms: string[]) => ms.reduce((s, m) => s + data.monthly[m].transactions, 0);
  const prev = same.map((m) => `${year - 1}${m.slice(4)}`);
  const growth = same.length ? (sum(same) / sum(prev) - 1) * 100 : null;
  const range = same.length ? `${monthName(same[0]).split(" ")[0]} to ${monthName(same.at(-1)!)}` : "";
  return (
    <MonthlyLinesCard
      title="Bitcoin transactions"
      what={`Bitcoin confirmed ${Math.round(perDay[months.at(-1)!] / 1000)}k transactions a day in ${monthName(months.at(-1)!)}.${
        growth !== null ? ` From ${range}, ${(sum(same) / 1e6).toFixed(1)} million transactions were confirmed, ${Math.abs(growth).toFixed(0)}% ${growth >= 0 ? "more" : "fewer"} than in the same months of ${year - 1}.` : ""
      }`}
      unitLabel="Confirmed transactions per day, monthly average"
      unit="count"
      series={[{ name: "Transactions per day", color: "var(--chart-2)", strong: true, data: perDay }]}
      notes={chartNotes(
        [
          "Transactions measure how much Bitcoin's block space is used, which sets what users pay in fees.",
          "More transactions do not always mean more users: batching, inscriptions and automated transfers can raise the count while active addresses fall.",
        ],
        ["Watch transactions against fees: rising counts with falling fees mean block space is plentiful, which leaves miners relying on the block subsidy."],
        [
          `Daily confirmed transactions (blockchain.com charts), averaged over each month with at least 28 days of data; the data currently runs to ${data.daily_through ? day(data.daily_through) : "a few weeks ago"}.`,
          "The year-on-year comparison uses only months present in both years.",
        ],
      )}
      source={{ label: "blockchain.com charts", href: data.sources.blockchain }}
    />
  );
}

export function BitcoinFees({ data }: { data: BitcoinNetworkData | null }) {
  if (!data) return <Unavailable what="Bitcoin fees" />;
  const months = Object.keys(data.monthly).filter((m) => data.monthly[m].days >= 28).sort().slice(-24);
  if (months.length < 12) return <Unavailable what="Bitcoin fees" />;
  const share = Object.fromEntries(months.map((m) => [m, (data.monthly[m].fees_usd / data.monthly[m].revenue_usd) * 100]));
  const avgFee = (ms: string[]) => ms.reduce((s, m) => s + data.monthly[m].fees_usd, 0) / ms.reduce((s, m) => s + data.monthly[m].transactions, 0);
  const year = Number(months.at(-1)!.slice(0, 4)) - (months.at(-1)!.endsWith("-01") ? 1 : 0);
  const same = comparable(data, year);
  const prev = same.map((m) => `${year - 1}${m.slice(4)}`);
  const fees = same.reduce((s, m) => s + data.monthly[m].fees_usd, 0);
  const revenue = same.reduce((s, m) => s + data.monthly[m].revenue_usd, 0);
  return (
    <MonthlyLinesCard
      title="Fees as a share of what miners earn"
      what={
        same.length
          ? `From ${monthName(same[0]).split(" ")[0]} to ${monthName(same.at(-1)!)}, fees paid miners ${usdM(fees)}, ${((fees / revenue) * 100).toFixed(2)}% of their ${usdB(revenue)} revenue; newly issued bitcoin paid the rest. The average fee was $${avgFee(same).toFixed(2)} a transaction, against $${avgFee(prev).toFixed(2)} in the same months of ${year - 1}.`
          : `Fees were ${share[months.at(-1)!].toFixed(2)}% of miner revenue in ${monthName(months.at(-1)!)}.`
      }
      unitLabel="Transaction fees as a share of miner revenue (block subsidy plus fees), %"
      unit="percent"
      series={[{ name: "Fees' share", color: "var(--chart-2)", strong: true, data: share }]}
      notes={chartNotes(
        [
          "Bitcoin's security budget is the subsidy plus fees. The subsidy halves every four years (next in 2028), so fees must grow for miners to stay paid without a rising price.",
          "A share below 1% means miners depend almost entirely on new issuance, which is the long-run question over Bitcoin's security model.",
        ],
        ["Watch fee share into the 2028 halving: without a larger fee market, the halving cuts miner revenue roughly in half at a given price."],
        [
          "Fees in US$ over miner revenue in US$ (block subsidy plus fees), both summed over each month with at least 28 days of data (blockchain.com charts).",
          "Average fee: fees over transactions confirmed in the same months.",
        ],
      )}
      source={{ label: "blockchain.com charts", href: data.sources.blockchain }}
    />
  );
}

// ---------- Protocol revenue ----------

/** Protocols whose three series are consistent: holders revenue ≤ revenue ≤ fees. */
function consistent(data: ProtocolRevenueData) {
  return data.protocols.filter((p) => {
    const y = p.last_365d;
    return y.fees > 0 && y.revenue <= y.fees * 1.02 && y.holders <= y.revenue * 1.02;
  });
}

export function ProtocolFeeSplit({ data }: { data: ProtocolRevenueData | null }) {
  if (!data) return <Unavailable what="protocol fees" />;
  const shown = consistent(data).slice(0, 10);
  if (shown.length < 4) return <Unavailable what="protocol fees" />;
  const colors = { holders: "var(--chart-3)", kept: "var(--chart-1)", suppliers: "var(--ink-4)" };
  const rows = shown.map((p) => {
    const y = p.last_365d;
    const holders = Math.min(y.holders, y.revenue);
    return {
      label: p.name,
      total: usdM(y.fees),
      parts: [
        { name: "Passed to token holders", value: holders, color: colors.holders },
        { name: "Kept by the protocol", value: Math.max(0, y.revenue - holders), color: colors.kept },
        { name: "Paid to liquidity providers and lenders", value: Math.max(0, y.fees - y.revenue), color: colors.suppliers },
      ],
    };
  });
  const byHolderShare = [...shown].sort((a, b) => b.last_365d.holders / b.last_365d.fees - a.last_365d.holders / a.last_365d.fees);
  const top = byHolderShare[0];
  const pendle = shown.find((p) => p.slug === "pendle");
  const share = (p: (typeof shown)[number]) => ((p.last_365d.holders / p.last_365d.fees) * 100).toFixed(0);
  const left = data.protocols.length - shown.length;
  return (
    <StackedBarsCard
      title="Where protocol fees go"
      what={`Over the past year ${top.name} passed ${share(top)}% of its ${usdM(top.last_365d.fees)} in fees to token holders, the most of the ${shown.length} protocols shown.${
        pendle ? ` Pendle passed ${share(pendle)}% of ${usdM(pendle.last_365d.fees)}.` : ""
      }`}
      unitLabel="Fees paid by users over the past 365 days, US$, by where they went"
      rows={rows}
      labelWidth="6rem"
      format={usdM}
      legend={
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2 mt-3">
          {[
            ["Passed to token holders", colors.holders],
            ["Kept by the protocol", colors.kept],
            ["Paid to liquidity providers and lenders", colors.suppliers],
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
          "Fees show demand for a protocol; the share passed to token holders (buybacks, burns or payments to stakers) is what makes a token more than a governance vote.",
          "Protocols that pass most fees to holders trade more like equities with a payout; those that keep revenue are building a treasury; those that pay most to suppliers are marketplaces where the token captures little.",
        ],
        [
          "Watch for changes in the token-holder share: fee switches, buyback programmes and governance votes move it, and markets price them quickly.",
          "Watch fees against token prices: a falling price with rising payouts raises the implied yield.",
        ],
        [
          "DefiLlama's fees (all that users paid), revenue (what the protocol keeps, treasury plus holders) and holders revenue (what reaches token holders), summed over the 365 days before the latest day.",
          "Paid to suppliers = fees − revenue. Kept by the protocol = revenue − holders revenue.",
          `Protocols where DefiLlama's series don't add up (holders revenue above revenue, or revenue above fees) are left out${left > 0 ? `: ${left} of ${data.protocols.length} this time` : ""}.`,
        ],
      )}
      source={{ label: "DefiLlama, fees and revenue", href: data.source }}
    />
  );
}

export function HyperliquidPayouts({ data }: { data: ProtocolRevenueData | null }) {
  const hl = data?.protocols.find((p) => p.slug === "hyperliquid");
  if (!data || !hl || !hl.has_holders) return <Unavailable what="Hyperliquid's payouts" />;
  const current = data.as_of.slice(0, 7);
  const months = Object.keys(hl.monthly.holders).sort().slice(-14);
  const rows = months.map((m) => ({
    month: m,
    value: Math.round((hl.monthly.holders[m] / 1e6) * 10) / 10,
    partial: m === current,
    details: [["Fees", usdM(hl.monthly.fees[m] ?? 0)] as [string, string], ["Share of fees", `${(((hl.monthly.holders[m] ?? 0) / (hl.monthly.fees[m] || 1)) * 100).toFixed(0)}%`] as [string, string]],
  }));
  const done = rows.filter((r) => !r.partial);
  if (done.length < 6) return <Unavailable what="Hyperliquid's payouts" />;
  const last = done.at(-1)!;
  const peak = done.reduce((a, r) => (r.value > a.value ? r : a), done[0]);
  const m = (v: number) => `$${v.toFixed(1)}M`;
  return (
    <MonthlyBarsCard
      title="Hyperliquid's buybacks for HYPE holders"
      what={`Hyperliquid's Assistance Fund received ${m(last.value)} in ${monthName(last.month)} to buy back HYPE${
        peak.month !== last.month ? `, against a peak of ${m(peak.value)} in ${monthName(peak.month)}` : ", the most of any month shown"
      }.`}
      unitLabel="Sent to token holders each month (Assistance Fund buybacks), US$ millions"
      rows={rows}
      color="var(--chart-3)"
      valueLabel="US$ million"
      notes={chartNotes(
        [
          "Almost all of Hyperliquid's trading fees go to its Assistance Fund, which buys HYPE on the market: one of the largest continuous buybacks in crypto.",
          "The buyback rises and falls with trading volume, so it is a direct read on the exchange's activity.",
        ],
        ["Watch whether new income, such as yield on USDC held on the exchange, adds to fee-funded buybacks as trading slows."],
        [
          "DefiLlama's holders revenue for Hyperliquid, summed by month. This month is shown faded while it is still running.",
          "DefiLlama counts fees when earned; the Fund's on-chain purchases can land a few days later.",
        ],
      )}
      source={{ label: "DefiLlama, Hyperliquid fees and revenue", href: data.source }}
    />
  );
}

// ---------- Hyperliquid markets ----------

const DEPLOYER_COLORS = ["var(--ink-4)", "var(--chart-3)", "var(--chart-1)", "var(--chart-4)", "var(--chart-7)", "var(--chart-2)", "var(--chart-5)"];

export function HyperliquidDeployers({ data }: { data: HyperliquidMarketsData | null }) {
  if (!data || data.latest.length < 2) return <Unavailable what="Hyperliquid's markets" />;
  const total = data.total_24h_usd;
  const ranked = [...data.latest].filter((r) => r.volume_24h_usd > 0).sort((a, b) => b.volume_24h_usd - a.volume_24h_usd);
  const outside = ranked.filter((r) => r.dex);
  const outsideTotal = outside.reduce((s, r) => s + r.volume_24h_usd, 0);
  const top = outside[0];
  const shown = ranked.slice(0, 8);
  const rest = ranked.slice(8).reduce((s, r) => s + r.volume_24h_usd, 0);
  const notes = chartNotes(
    [
      "Since HIP-3, outside teams can list their own perpetual markets on Hyperliquid, such as stocks, indices and commodities, using its order book and margin system.",
      "The outside teams' share shows whether Hyperliquid is becoming a platform others build exchanges on, not just an exchange, and it spreads volume beyond crypto prices.",
    ],
    [
      "Watch the outside share over the coming weeks: a lasting rise means traders are using Hyperliquid for assets beyond crypto.",
      "Watch concentration: one dominant outside team is a single point of dependence for that volume.",
    ],
    [
      "Notional volume over the 24 hours to the time of each daily run (about 04:00 UTC), summed over each deployer's markets, from Hyperliquid's public API (metaAndAssetCtxs, dayNtlVlm).",
      "Hyperliquid's API keeps no history, so the daily series starts with the first run and grows by one day each day.",
    ],
  );
  const source = { label: "Hyperliquid API", href: data.source };

  if (data.daily.length >= 7) {
    const keys = [...new Set(data.daily.flatMap((d) => Object.keys(d.volume_usd)))];
    const totals = Object.fromEntries(keys.map((k) => [k, data.daily.reduce((s, d) => s + (d.volume_usd[k] ?? 0), 0)]));
    const order = ["Hyperliquid", ...keys.filter((k) => k !== "Hyperliquid").sort((a, b) => totals[b] - totals[a])];
    const main = order.slice(0, 6);
    const name = (k: string) => (k === "Hyperliquid" ? "Hyperliquid's own markets" : (data.names[k] ?? k));
    const series = [...main.map((k, i) => ({ name: name(k), color: DEPLOYER_COLORS[i] })), ...(order.length > 6 ? [{ name: "Other teams", color: DEPLOYER_COLORS[6] }] : [])];
    const rows: DayRow[] = data.daily.map((d) => {
      const row: DayRow = { day: d.date, total: 0 };
      for (const k of main) row[name(k)] = (d.volume_usd[k] ?? 0) / 1e9;
      if (order.length > 6) row["Other teams"] = order.slice(6).reduce((s, k) => s + (d.volume_usd[k] ?? 0), 0) / 1e9;
      row.total = series.reduce((s, x) => s + Number(row[x.name] ?? 0), 0);
      return row;
    });
    return (
      <DailyStackedBarsCard
        title="Hyperliquid volume by who listed the market"
        what={`Outside teams' markets were ${((outsideTotal / total) * 100).toFixed(0)}% of Hyperliquid's ${usdB(total)} perpetual volume in the latest 24 hours${
          top ? `; ${top.name} alone was ${((top.volume_24h_usd / total) * 100).toFixed(0)}%` : ""
        }.`}
        unitLabel="Perpetual futures volume each day, US$ billions"
        rows={rows}
        series={series}
        unit="usdBillions"
        notes={notes}
        source={source}
      />
    );
  }

  return (
    <RankedBarsCard
      title="Hyperliquid volume by who listed the market"
      what={`Outside teams' markets were ${((outsideTotal / total) * 100).toFixed(0)}% of Hyperliquid's ${usdB(total)} perpetual volume in the 24 hours to ${day(data.as_of)}${
        top ? `; ${top.name} alone was ${((top.volume_24h_usd / total) * 100).toFixed(0)}%` : ""
      }. A daily history starts building from this date.`}
      unitLabel="Perpetual futures volume over 24 hours, US$, by who listed the market"
      rows={[
        ...shown.map((r) => ({
          name: r.dex ? r.name : "Hyperliquid's own markets",
          value: r.volume_24h_usd,
          label: usdM(r.volume_24h_usd),
          color: r.dex ? "var(--chart-3)" : "var(--ink-4)",
          details: [["Share", `${((r.volume_24h_usd / total) * 100).toFixed(1)}%`], ["Markets", String(r.markets)], ["Open interest", usdM(r.open_interest_usd)]] as [string, string][],
        })),
        ...(rest > 0 ? [{ name: `${ranked.length - 8} other teams`, value: rest, label: usdM(rest), muted: true }] : []),
      ]}
      notes={notes}
      source={source}
    />
  );
}

// ---------- Token returns ----------

export function TokenReturns({ data }: { data: TokenReturnsData | null }) {
  if (!data) return <Unavailable what="token returns" />;
  const tokens = data.tokens.filter((t) => t.prev_year_pct !== null).sort((a, b) => b.prev_year_pct! - a.prev_year_pct!);
  if (tokens.length < 10) return <Unavailable what="token returns" />;
  const up = tokens.filter((t) => t.prev_year_pct! > 0).length;
  const btc = tokens.find((t) => t.id === "bitcoin");
  const eth = tokens.find((t) => t.id === "ethereum");
  const rows: DivergingRow[] = tokens.map((t) => ({
    name: `${t.name} (${t.symbol})`,
    value: t.prev_year_pct!,
    label: pctLabel(t.prev_year_pct!),
    details: [["Market value now", `$${t.market_cap_usd_bn.toFixed(1)}B`], ...(t.ytd_pct !== null ? [[`${data.year} so far`, pctLabel(t.ytd_pct)] as [string, string]] : [])],
  }));
  return (
    <DivergingBarsCard
      title={`${data.prev_year} returns of the largest tokens`}
      what={`${up} of the ${tokens.length} tokens worth $${data.min_market_cap_usd_bn}B or more ended ${data.prev_year} higher. ${tokens[0].name} led with ${pctLabel(tokens[0].prev_year_pct!)}${
        btc && eth ? `, while Bitcoin returned ${pctLabel(btc.prev_year_pct!)} and Ether ${pctLabel(eth.prev_year_pct!)}` : ""
      }.`}
      unitLabel={`Price change from 1 January ${data.prev_year} to 1 January ${data.year}, %`}
      rows={rows}
      clip={120}
      notes={chartNotes(
        [
          "A year of mostly falling prices with a few large gainers shows money concentrating in tokens with their own revenue or story, rather than rising with the market.",
          "The gainers' common thread is worth reading against protocol fees: tokens with buybacks funded by real revenue held up better than those without.",
        ],
        ["Watch whether this year's leaders keep their gains as the new year starts, or whether last year's losers rebound."],
        [
          "Prices at 00:00 UTC on 1 January (DefiLlama coin prices, CoinGecko ids).",
          `Tokens worth $${data.min_market_cap_usd_bn}B or more on CoinGecko today, leaving out stablecoins, wrapped, bridged and liquid-staking tokens and tokenised gold, which track another asset, and tokens priced near $1 at both dates that moved less than 10% (tokenised funds).`,
          "Because the list is today's large tokens, tokens that fell below $1B during the year are missing, so returns look better than the market's. Bars beyond ±120% are cut; labels give the full change.",
        ],
      )}
      source={{ label: "DefiLlama coin prices, CoinGecko", href: data.sources.defillama }}
    />
  );
}

// ---------- Strategy ----------

const quarterName = (q: string) => `${q.slice(5)} ${q.slice(0, 4)}`;

export function StrategyPnl({ data }: { data: StrategyPnlData | null }) {
  if (!data || data.quarters.length < 3) return <Unavailable what="Strategy's bitcoin gains" />;
  const e = data.estimate;
  const rows: DivergingRow[] = data.quarters.map((q) => ({
    name: quarterName(q.quarter),
    value: q.usd_bn,
    label: `${signed(q.usd_bn)}B`,
    details: q.calculated ? [["Worked out", q.formula ?? ""]] : undefined,
  }));
  if (e) rows.push({ name: `${quarterName(e.quarter)} est.`, value: e.usd_bn, label: `${signed(e.usd_bn)}B`, estimate: true });
  const reported = data.quarters;
  const worst = reported.reduce((a, q) => (q.usd_bn < a.usd_bn ? q : a), reported[0]);
  const last = reported.at(-1)!;
  return (
    <DivergingBarsCard
      title="Strategy's paper gains and losses on bitcoin"
      what={
        e
          ? `On our estimate Strategy's bitcoin ${e.usd_bn < 0 ? "lost" : "gained"} about $${Math.abs(e.usd_bn).toFixed(1)}B in ${quarterName(e.quarter)}${
              e.usd_bn < worst.usd_bn ? `, more than the largest reported quarterly loss, $${Math.abs(worst.usd_bn).toFixed(1)}B in ${quarterName(worst.quarter)}` : ""
            }, with Bitcoin at ${price(e.price_end)} on ${day(e.price_date)} against ${price(e.price_start)} at the start of the quarter.`
          : `Strategy reported a ${last.usd_bn < 0 ? "loss" : "gain"} of $${Math.abs(last.usd_bn).toFixed(1)}B on its bitcoin in ${quarterName(last.quarter)}.`
      }
      unitLabel="Unrealized gain or loss on digital assets in each quarter, US$ billions"
      rows={rows}
      notes={chartNotes(
        [
          "Since 2025 Strategy marks its bitcoin to market each quarter, so its reported earnings swing by billions with Bitcoin's price.",
          "Large paper losses don't cost cash, but they shrink the equity cushion behind its debt and preferred shares, and they can affect index eligibility that depends on profits.",
        ],
        [
          "Watch the reported figure against the estimate when Strategy files: bitcoin bought during the quarter moves it.",
          "Watch how Strategy funds dividends on its preferred shares if losses persist.",
        ],
        [
          "Reported figures: unrealized gain or loss on digital assets from Strategy's 10-Q and 10-K filings (SEC XBRL). A fourth quarter is the full year less nine months.",
          e
            ? `Estimate (outlined): fair value of bitcoin held at the last reported quarter end ($${e.fair_value_start_usd_bn.toFixed(1)}B) × (Bitcoin price at ${e.complete ? "the quarter's end" : "the latest date"} / price at the start − 1), prices from DefiLlama at 4 p.m. New York. It leaves out bitcoin bought during the quarter and is ours, not Strategy's.`
            : "No estimate is shown until the next quarter begins.",
        ],
      )}
      source={{ label: "Strategy filings, SEC EDGAR", href: data.source }}
    />
  );
}
