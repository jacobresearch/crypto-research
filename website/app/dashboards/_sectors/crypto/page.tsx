import type { Metadata } from "next";
import Link from "next/link";
import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import RankedBarsCard, { type RankedRow } from "@/components/RankedBarsCard";
import type { CryptoMarketData } from "@/lib/crypto";
import type { CryptoInferenceData } from "@/lib/cryptoInference";
import { InferenceTokens, VeniceRevenue } from "./AiInference";
import {
  BitcoinFees,
  BitcoinTransactions,
  DifficultyHistory,
  DifficultyYears,
  HyperliquidDeployers,
  HyperliquidPayouts,
  ProtocolFeeSplit,
  StrategyPnl,
  TokenReturns,
} from "./Onchain";
import { DepinReturns, DepinSupply, type DepinMarketsData } from "./Depin";
import { HeliumBurnVsRewards, HeliumUsage, type HeliumNetworkData } from "./Helium";
import type { BitcoinNetworkData, HyperliquidMarketsData, ProtocolRevenueData, StrategyPnlData, TokenReturnsData } from "@/lib/cryptoNetwork";
import { formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import { allReports, makeSlug, seriesMeta, type SeriesKey } from "@/app/reports/data";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Crypto — Market Intelligence — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const pct = (v: number) => `${v >= 10 ? Math.round(v) : v.toFixed(1)}%`;
const usd = (bn: number) =>
  bn >= 1000 ? `$${(bn / 1000).toFixed(2)}T` : bn >= 1 ? `$${bn.toFixed(bn >= 10 ? 0 : 1)}B` : `$${Math.round(bn * 1000)}M`;
const price = (v: number) => `$${Math.round(v).toLocaleString("en-US")}`;
const count = (v: number) => Math.round(v).toLocaleString("en-US");
const monthName = (m: string) => formatMonth(`${m}-01`);
const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const change = (now: number, then: number) => (now / then - 1) * 100;
const direction = (v: number) => `${v < 0 ? "down" : "up"} ${Math.abs(v).toFixed(0)}%`;

const GECKO = (data: CryptoMarketData) => ({ label: "CoinGecko", href: data.sources.coingecko });
const LLAMA = (data: CryptoMarketData) => ({ label: "DefiLlama, DEX volumes", href: data.sources.defillama });

function Unavailable() {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the crypto market data right now. Please check back shortly.
    </p>
  );
}

/** Months every exchange has, so monthly totals compare the same exchanges. */
function commonMonths(data: CryptoMarketData): string[] {
  const sets = data.exchanges.map((e) => new Set(Object.keys(e.monthly_volume_usd_bn)));
  return [...(sets[0] ?? [])].filter((m) => sets.every((s) => s.has(m))).sort();
}

function BitcoinPrice({ data }: { data: CryptoMarketData }) {
  const months = Object.keys(data.btc_month_end_usd).sort();
  if (months.length < 6) return <Unavailable />;
  const g = data.global;
  const first = months[0];
  const peak = months.reduce((best, m) => (data.btc_month_end_usd[m] > data.btc_month_end_usd[best] ? m : best), first);

  return (
    <MonthlyLinesCard
      title="Bitcoin and the market"
      what={`Bitcoin was ${price(g.btc_price_usd)} on ${day(data.as_of)}, ${direction(change(g.btc_price_usd, data.btc_month_end_usd[peak]))} from its highest month-end price of the past year, ${price(
        data.btc_month_end_usd[peak],
      )} in ${monthName(peak)}. All crypto assets were worth ${usd(g.market_cap_usd_bn)}, with Bitcoin ${pct(g.btc_share_pct)} of the total and Ether ${pct(g.eth_share_pct)}.`}
      unitLabel="Bitcoin price at each month's end, US$"
      unit="count"
      series={[{ name: "Bitcoin", color: "var(--chart-1)", strong: true, data: data.btc_month_end_usd }]}
      notes={chartNotes(
        [
          "Bitcoin's price sets the tone for the whole market: exchange revenues, trading volumes, company treasuries and fundraising all move with it.",
          "Bitcoin's share of the total shows where money sits within crypto. A rising share usually means investors are favouring the largest, most liquid asset over the rest.",
          "Spot ETFs and listed companies now hold a large share of Bitcoin, so flows from traditional investors matter more to the price than in earlier cycles.",
        ],
        [
          "Watch Bitcoin's share of the total: a falling share alongside a rising price has marked periods of broader speculation.",
          "Watch company and ETF holdings for whether institutional buying continues through price falls.",
          "The institutional-adoption narrative weakens if company buyers turn into sellers to cover debts.",
        ],
        [
          "Bitcoin's US$ price at the last day of each finished month, from CoinGecko. The latest price is the most recent day.",
          "Total market value and shares are CoinGecko's figures across every asset it tracks.",
        ],
      )}
      source={GECKO(data)}
    />
  );
}

function SpotTrading({ data }: { data: CryptoMarketData }) {
  const months = commonMonths(data).filter((m) => data.dex_monthly_usd_bn[m] !== undefined);
  if (months.length < 6) return <Unavailable />;
  const cex = Object.fromEntries(months.map((m) => [m, data.exchanges.reduce((s, e) => s + e.monthly_volume_usd_bn[m], 0)]));
  const dex = Object.fromEntries(months.map((m) => [m, data.dex_monthly_usd_bn[m]]));
  const share = (m: string) => (dex[m] / (dex[m] + cex[m])) * 100;
  const [first, last] = [months[0], months[months.length - 1]];

  return (
    <MonthlyLinesCard
      title="Where crypto trades"
      what={`The ${data.exchanges.length} most trusted exchanges handled ${usd(cex[last])} of spot trading in ${monthName(last)}, and on-chain exchanges ${usd(
        dex[last],
      )}. On-chain venues were ${pct(share(last))} of the two combined, against ${pct(share(first))} in ${monthName(first)}.`}
      unitLabel="Spot trading volume each month, US$ billions"
      unit="usdBillions"
      series={[
        { name: `${data.exchanges.length} trusted exchanges`, color: "var(--chart-1)", strong: true, data: cex },
        { name: "On-chain exchanges", color: "var(--chart-2)", data: dex },
      ]}
      notes={chartNotes(
        [
          "Trading volume drives exchange revenue, so this is the clearest read on the health of the businesses built on crypto trading.",
          "On-chain exchanges' share measures whether trading is moving to venues without an operator to hold customer funds, a shift that takes fee revenue from centralised exchanges.",
          "Volume rises and falls with prices: traders are most active when prices are moving fast.",
        ],
        [
          "Watch the on-chain share: a lasting rise would signal a structural change in where crypto trades.",
          "Watch volume relative to price; volume falling faster than price points to traders leaving.",
          "The narrative of on-chain trading weakens if its share only rises in speculative bursts, such as new token launches, and falls back afterwards.",
        ],
        [
          `Trusted exchanges: the ${data.exchanges.length} highest on CoinGecko's trust ranking. Their daily volume in Bitcoin is valued at each day's Bitcoin price and summed by month. Volume is as each exchange reports it.`,
          `On-chain exchanges: DefiLlama's DEX volumes, leaving out ${data.dex_offchain_left_out.length} venues it lists that trade off-chain, such as prediction markets.`,
          "Only finished months are shown, and only months every exchange reports.",
        ],
      )}
      source={LLAMA(data)}
    />
  );
}

function Exchanges({ data }: { data: CryptoMarketData }) {
  const months = commonMonths(data);
  if (months.length < 1 || data.exchanges.length < 5) return <Unavailable />;
  const last = months[months.length - 1];
  const total = data.exchanges.reduce((s, e) => s + e.monthly_volume_usd_bn[last], 0);
  const ranked = [...data.exchanges].sort((a, b) => b.monthly_volume_usd_bn[last] - a.monthly_volume_usd_bn[last]);
  const [top] = ranked;
  // How many of the next exchanges, combined, still trade less than the largest.
  let outsold = 0;
  for (let i = 1, sum = 0; i < ranked.length; i++) {
    sum += ranked[i].monthly_volume_usd_bn[last];
    if (sum >= top.monthly_volume_usd_bn[last]) break;
    outsold = i;
  }
  const rows: RankedRow[] = ranked.map((e) => ({
    name: e.name,
    value: e.monthly_volume_usd_bn[last],
    label: usd(e.monthly_volume_usd_bn[last]),
    details: [
      ["Share of these exchanges", pct((e.monthly_volume_usd_bn[last] / total) * 100)],
      ["Registered in", e.country ?? "n/a"],
      ["CoinGecko trust rank", e.trust_rank ? String(e.trust_rank) : "n/a"],
    ] as [string, string][],
  }));

  return (
    <RankedBarsCard
      title="The largest exchanges"
      what={`${top.name} handled ${usd(top.monthly_volume_usd_bn[last])} of spot trading in ${monthName(last)}, ${pct(
        (top.monthly_volume_usd_bn[last] / total) * 100,
      )} of the ${data.exchanges.length} most trusted exchanges' volume.`}
      unitLabel={`Spot trading volume in ${monthName(last)}, US$ (hover for share, country and trust rank)`}
      rows={rows}
      notes={chartNotes(
        [
          outsold >= 2
            ? `${top.name} handles more spot trading than the next ${outsold} trusted exchanges combined, so its regulatory position is a risk for the whole market.`
            : "No single exchange dominates spot trading, so the market is less exposed to any one venue's regulatory problems.",
          "US-regulated exchanges trade less but serve the institutions and ETF issuers that now drive much of the demand.",
          "Market share shifts slowly; a lasting move usually follows a regulatory action, a new product such as tokenized stocks, or a loss of trust.",
        ],
        [
          "Watch US exchanges' share as clearer rules arrive.",
          "Watch for exchanges adding stocks and other traditional assets, which would make them compete with brokers.",
          "The narrative of a maturing, regulated market weakens if share keeps flowing to offshore venues.",
        ],
        [
          "Volume is each exchange's reported spot volume, valued in US dollars at each day's Bitcoin price. Derivatives are not included.",
          "Exchanges are CoinGecko's top 10 by trust score, which weighs liquidity, security and how reliable reported volume is.",
        ],
      )}
      source={GECKO(data)}
    />
  );
}

function OnChainVenues({ data }: { data: CryptoMarketData }) {
  if (data.dex_venues.length < 5) return <Unavailable />;
  const total = data.dex_venues.reduce((s, v) => s + v.volume_30d_usd_bn, 0);
  const [top] = data.dex_venues;
  const rows: RankedRow[] = data.dex_venues.map((v) => ({
    name: v.name,
    value: v.volume_30d_usd_bn,
    label: usd(v.volume_30d_usd_bn),
    details: [
      ["Share of the venues shown", pct((v.volume_30d_usd_bn / total) * 100)],
      ["Chains", String(v.chain_count)],
    ] as [string, string][],
  }));

  return (
    <RankedBarsCard
      title="The largest on-chain exchanges"
      what={`${top.name} handled ${usd(top.volume_30d_usd_bn)} over the past 30 days, ${pct((top.volume_30d_usd_bn / total) * 100)} of the ${
        data.dex_venues.length
      } largest on-chain venues.`}
      unitLabel="Trading volume over the past 30 days, US$ (hover for share and chains)"
      rows={rows}
      notes={chartNotes(
        [
          "On-chain exchanges compete on fees, the chains they run on and the tokens they list first.",
          "Venues tied to one chain rise and fall with that chain's activity, such as new token launches on Solana or Base.",
          "Order-book venues on fast chains are starting to compete with centralised exchanges on speed and depth.",
        ],
        [
          "Watch whether any venue outside Ethereum keeps a top-three place for more than a few months.",
          "Watch order-book venues' share, which signals on-chain trading moving beyond simple swaps.",
          "The narrative weakens if volume is concentrated in short-lived token launches.",
        ],
        [
          "30-day volume from DefiLlama, with all versions of a protocol combined under its largest version's name.",
          `Off-chain venues DefiLlama lists among exchanges, such as ${data.dex_offchain_left_out.slice(0, 2).join(" and ")}, are left out.`,
        ],
      )}
      source={LLAMA(data)}
    />
  );
}

function Derivatives({ data }: { data: CryptoMarketData }) {
  if (data.derivatives.length < 5) return <Unavailable />;
  const total = data.derivatives.reduce((s, d) => s + d.open_interest_usd_bn, 0);
  const [top] = data.derivatives;
  const onChain = data.derivatives.find((d) => /hyperliquid|dydx|aster|lighter/i.test(d.name));
  const rows: RankedRow[] = data.derivatives.map((d) => ({
    name: d.name.replace(/ \((Futures|Derivatives)\)$/, ""),
    value: d.open_interest_usd_bn,
    label: usd(d.open_interest_usd_bn),
    details: [
      ["Share of these exchanges", pct((d.open_interest_usd_bn / total) * 100)],
      ["Volume, past 24 hours", usd(d.volume_24h_usd_bn)],
    ] as [string, string][],
  }));

  return (
    <RankedBarsCard
      title="Derivatives open interest"
      what={`Open positions on the ${data.derivatives.length} largest derivatives exchanges were worth ${usd(total)} on ${day(data.as_of)}. ${top.name.replace(
        / \((Futures|Derivatives)\)$/,
        "",
      )} held ${pct((top.open_interest_usd_bn / total) * 100)} of it.`}
      unitLabel="Value of open futures and perpetual positions by exchange, US$ (hover for 24-hour volume)"
      rows={rows}
      notes={chartNotes(
        [
          "Open interest measures leverage: the value of futures and perpetual positions still open. High open interest against spot volume means a market prone to forced selling.",
          "Most crypto trading by value is in derivatives, not spot, so these exchanges set prices more than spot venues do.",
          onChain
            ? `${onChain.name.replace(/ \((Futures|Derivatives)\)$/, "")}, an on-chain exchange, is among the largest, a sign that leveraged trading is moving on-chain too.`
            : "Centralised exchanges still hold almost all open positions; no on-chain venue is among the largest.",
        ],
        [
          "Watch total open interest against the market's value: a fast rise has often come before sharp falls.",
          "Watch on-chain derivatives' share of open interest.",
          "The narrative of a less leveraged, more institutional market weakens if open interest keeps hitting new highs on offshore venues.",
        ],
        [
          "Open interest and volume as each exchange reports them to CoinGecko, valued at the day's Bitcoin price. Some exchanges' reported figures are hard to verify, so treat the ranking below the largest venues with caution.",
          "Today's figures only; the history builds from the first run.",
        ],
      )}
      source={GECKO(data)}
    />
  );
}

function CompanyHolders({ data, coin }: { data: CryptoMarketData; coin: "bitcoin" | "ethereum" }) {
  const t = data.treasuries[coin];
  if (!t || t.companies.length < 5) return <Unavailable />;
  const unit = coin === "bitcoin" ? "BTC" : "ETH";
  const name = coin === "bitcoin" ? "Bitcoin" : "Ether";
  const [top] = t.companies;
  const shown = t.companies.reduce((s, c) => s + c.holdings, 0);
  const rows: RankedRow[] = [
    ...t.companies.map((c) => ({
      name: c.name,
      value: c.holdings,
      label: `${count(c.holdings)} ${unit}`,
      details: [
        ["Worth", usd(c.value_usd_bn)],
        ["Share of supply", c.share_of_supply_pct !== null ? `${c.share_of_supply_pct.toFixed(2)}%` : "n/a"],
        ["Country", c.country ?? "n/a"],
      ] as [string, string][],
    })),
    ...(t.company_count > t.companies.length
      ? [{ name: `${t.company_count - t.companies.length} other companies`, value: t.total_holdings - shown, label: `${count(t.total_holdings - shown)} ${unit}`, muted: true }]
      : []),
  ];

  return (
    <RankedBarsCard
      title={`Companies holding ${name}`}
      what={`${t.company_count} listed companies hold ${count(t.total_holdings)} ${unit}, worth ${usd(t.total_value_usd_bn)}${
        t.share_of_supply_pct !== null ? ` and ${pct(t.share_of_supply_pct)} of all ${unit}` : ""
      }. ${top.name} holds ${pct((top.holdings / t.total_holdings) * 100)} of that.`}
      unitLabel={`${name} held by listed companies, ${unit} (hover for value and share of supply)`}
      rows={rows}
      notes={chartNotes(
        coin === "bitcoin"
          ? [
              "Companies buying Bitcoin with borrowed or newly raised money became one of the largest sources of demand, led by one company holding most of the total.",
              "Their buying depends on investors paying more for their shares than the Bitcoin they hold, which lets them issue shares to buy more.",
              "When prices fall, those that borrowed to buy may have to sell, turning a source of demand into a source of supply.",
            ]
          : [
              "Companies began holding Ether as a treasury asset later than Bitcoin, often to earn staking income on it.",
              "Holdings are concentrated in a handful of companies that raised money specifically to buy Ether.",
              "Like Bitcoin treasury companies, they depend on investors valuing their shares above the Ether they hold.",
            ],
        [
          `Watch the total ${unit} held: whether companies keep buying through price falls.`,
          "Watch for companies selling to repay debt or buy back shares, an early sign of strain.",
          "The narrative weakens if new buyers stop appearing and holdings stay with a few large companies.",
        ],
        [
          `Holdings of listed companies as tracked by CoinGecko's public treasury list, valued at today's ${name} price.`,
          "Spot ETFs are not included. ETF flows need a paid data source.",
        ],
      )}
      source={{ label: "CoinGecko, public companies' treasuries", href: "https://www.coingecko.com/en/treasuries" }}
    />
  );
}

function latestReport(series: SeriesKey) {
  const [latest] = allReports()
    .filter((r) => r.series === series)
    .sort((a, b) => b.year - a.year || MONTHS.indexOf(b.month) - MONTHS.indexOf(a.month));
  return latest
    ? { href: `/reports/${makeSlug(series, latest.month, latest.year)}`, title: seriesMeta[series].label, date: `${latest.month} ${latest.year}` }
    : null;
}

export default async function CryptoPage() {
  const [data, inference, network, protocols, hyperliquid, returns, strategy, depin, helium] = await Promise.all([
    fetchSignalMetadata<CryptoMarketData>("crypto_market"),
    fetchSignalMetadata<CryptoInferenceData>("crypto_inference_tokens"),
    fetchSignalMetadata<BitcoinNetworkData>("bitcoin_network"),
    fetchSignalMetadata<ProtocolRevenueData>("protocol_revenue"),
    fetchSignalMetadata<HyperliquidMarketsData>("hyperliquid_markets"),
    fetchSignalMetadata<TokenReturnsData>("token_returns"),
    fetchSignalMetadata<StrategyPnlData>("strategy_bitcoin_pnl"),
    fetchSignalMetadata<DepinMarketsData>("depin_markets"),
    fetchSignalMetadata<HeliumNetworkData>("helium_network"),
  ]);
  const reports = (["exchange-review", "institutional-adoption"] as const).map(latestReport).filter((r) => r !== null);

  return (
    <section>

      <h2 id="market" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Market
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        {data ? <BitcoinPrice data={data} /> : <Unavailable />}
        <TokenReturns data={returns} />
      </div>

      <h2 id="bitcoin-network" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Bitcoin Network
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <DifficultyYears data={network} />
        <DifficultyHistory data={network} />
        <BitcoinTransactions data={network} />
        <BitcoinFees data={network} />
      </div>

      <h2 id="protocol-revenue" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Protocol Revenue
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <ProtocolFeeSplit data={protocols} />
        <HyperliquidPayouts data={protocols} />
        <HyperliquidDeployers data={hyperliquid} />
      </div>

      <h2 id="depin" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        DePIN
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <DepinSupply data={depin} />
        <DepinReturns data={depin} />
        <HeliumBurnVsRewards data={helium} />
        <HeliumUsage data={helium} />
      </div>

      <h2 id="trading" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Spot Trading
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        {data ? (
          <>
            <SpotTrading data={data} />
            <Exchanges data={data} />
            <OnChainVenues data={data} />
          </>
        ) : (
          <Unavailable />
        )}
      </div>

      <h2 id="derivatives" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Derivatives
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">{data ? <Derivatives data={data} /> : <Unavailable />}</div>

      <h2 id="institutions" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Company Holders
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        {data ? (
          <>
            <CompanyHolders data={data} coin="bitcoin" />
            <CompanyHolders data={data} coin="ethereum" />
          </>
        ) : (
          <Unavailable />
        )}
        <StrategyPnl data={strategy} />
      </div>

      <h2 id="ai-inference" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        AI Inference
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <InferenceTokens data={inference} />
        <VeniceRevenue />
      </div>

      {reports.length > 0 && (
        <div className="mt-12">
          <h2 className="text-2xl mb-4" style={serif}>
            Latest research
          </h2>
          {reports.map((r) => (
            <article key={r.href} className="border-t border-line py-4">
              <p className="text-sm text-ink-3">{r.date}</p>
              <Link href={r.href} className="hover:text-accent underline underline-offset-4">
                {r.title}
              </Link>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
