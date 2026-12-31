import type { Metadata } from "next";
import Link from "next/link";
import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import RankedBarsCard, { type RankedRow } from "@/components/RankedBarsCard";
import StackedShareCard from "@/components/StackedShareCard";
import type { StablecoinSupplyData } from "@/lib/deglobalisation";
import { formatMonth, OTHER } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import type { StablecoinMarketData } from "@/lib/stablecoins";
import { allReports, makeSlug, seriesMeta } from "../../reports/data";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Stablecoins — Market Intelligence — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const pct = (v: number) => `${v >= 10 ? Math.round(v) : v.toFixed(1)}%`;
const signed = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(1)}%`;
const usd = (bn: number) => (bn >= 1 ? `$${bn.toFixed(bn >= 10 ? 1 : 2)}B` : `$${Math.round(bn * 1000)}M`);
const monthName = (m: string) => formatMonth(`${m}-01`);
const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const sum = (values: Record<string, number>) => Object.values(values).reduce((s, v) => s + v, 0);

// Bottom of the stack first, so Tether sits on the axis.
const ISSUER_COLORS = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)", "var(--chart-5)", "var(--chart-6)"];

const MARKET_SOURCE = (data: StablecoinMarketData) => ({ label: "DefiLlama, stablecoins", href: data.source });
const COVERAGE = (data: StablecoinMarketData) =>
  `Every stablecoin DefiLlama tracks (${data.coin_count} with supply on ${day(data.as_of)}). Dollar stablecoins count at $1 each; others at their market price in dollars.`;

function Unavailable({ what = "the stablecoin data" }: { what?: string }) {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load {what} right now. Please check back shortly.
    </p>
  );
}

function Supply({ data }: { data: StablecoinSupplyData }) {
  const months = Object.keys(data.months).sort();
  if (months.length < 24) return <Unavailable what="stablecoin supply" />;
  const total = Object.fromEntries(months.map((m) => [m, sum(data.months[m])]));
  const latest = months[months.length - 1];
  // The latest month may not be over: compare the latest day with the same month a year earlier.
  const yearAgo = `${Number(latest.slice(0, 4)) - 1}${latest.slice(4)}`;
  const peak = months.reduce((best, m) => (total[m] > total[best] ? m : best), months[0]);
  const growth = total[yearAgo] ? (data.latest_total / total[yearAgo] - 1) * 100 : null;
  const belowPeak = peak !== latest && total[peak] > data.latest_total;

  return (
    <MonthlyLinesCard
      title="Stablecoins in circulation"
      what={`Stablecoins worth ${usd(data.latest_total)} were in circulation on ${day(data.latest_day)}${
        growth === null ? "" : `, ${growth < 0 ? "down" : "up"} ${Math.abs(growth).toFixed(1)}% on ${monthName(yearAgo)}`
      }${belowPeak ? ` and below the peak of ${usd(total[peak])} at the end of ${monthName(peak)}` : ""}.`}
      unitLabel="Stablecoins in circulation at each month's end, all currencies, US$ billions"
      unit="usdBillions"
      series={[{ name: "All stablecoins", color: "var(--chart-1)", strong: true, data: total }]}
      notes={chartNotes(
        [
          "Supply is the closest thing crypto has to a money supply: new stablecoins are minted when dollars come in and burned when they leave, so the line tracks capital entering and leaving on-chain markets.",
          "Most reserves sit in short-term US Treasury bills and bank deposits, so stablecoin growth is also new demand for short-dated US government debt.",
          "Supply responds to interest rates: holders earn nothing directly while issuers earn the reserve yield, so high rates make holding stablecoins costlier relative to money market funds.",
        ],
        [
          "Watch whether supply makes new highs, which has tended to accompany rising on-chain trading and lending activity.",
          "Watch the share outside crypto trading, such as payments and remittances, which would make supply less tied to crypto prices.",
          "The narrative weakens if supply stalls while crypto prices rise, which would suggest growth is coming from leverage rather than new money.",
        ],
        [
          "Month-end supply of every stablecoin DefiLlama tracks, in all currencies, valued in US dollars. The latest figure is the most recent day.",
          "The Macro dashboard shows the same data split into dollar and non-dollar stablecoins.",
        ],
      )}
      source={{ label: "DefiLlama, stablecoins", href: data.source }}
    />
  );
}

function IssuerShare({ data, supply }: { data: StablecoinMarketData; supply: StablecoinSupplyData | null }) {
  // Largest first by latest month-end supply; the database does not keep the keys in order.
  const latestOf = (s: string) => {
    const m = Object.keys(data.issuer_history[s]).sort();
    return m.length ? data.issuer_history[s][m[m.length - 1]] : 0;
  };
  const symbols = Object.keys(data.issuer_history).sort((a, b) => latestOf(b) - latestOf(a));
  const months = Object.keys(supply?.months ?? {});
  // Quarter ends with both a total and a value for Tether, keyed by the quarter's first month.
  const quarterEnds = months
    .filter((m) => ["03", "06", "09", "12"].includes(m.slice(5)) && data.issuer_history[symbols[0]]?.[m] !== undefined)
    .sort();
  if (!supply || symbols.length < 3 || quarterEnds.length < 6) return <Unavailable what="issuer history" />;
  const quarters: Record<string, Record<string, number>> = {};
  for (const m of quarterEnds) {
    const total = sum(supply.months[m]);
    const shares: Record<string, number> = {};
    for (const s of symbols) {
      const v = data.issuer_history[s][m];
      if (v !== undefined) shares[s] = (v / total) * 100;
    }
    shares[OTHER] = Math.max(0, 100 - sum(shares));
    const start = `${m.slice(0, 5)}${String(Number(m.slice(5)) - 2).padStart(2, "0")}`;
    quarters[start] = shares;
  }
  const colors = Object.fromEntries([...symbols.map((s, i) => [s, ISSUER_COLORS[i]]), [OTHER, "var(--ink-4)"]]);
  const keys = Object.keys(quarters).sort();
  const [first, last] = [quarters[keys[0]], quarters[keys[keys.length - 1]]];
  const [lead, second] = symbols;
  const top2 = (q: Record<string, number>) => (q[lead] ?? 0) + (q[second] ?? 0);

  return (
    <StackedShareCard
      title="Who issues the supply"
      what={`${lead} held ${pct(last[lead])} of all stablecoins at the latest quarter end and ${second} ${pct(
        last[second],
      )}. Together they went from ${pct(top2(first))} to ${pct(top2(last))} over three years.`}
      unitLabel="Share of all stablecoins in circulation at each quarter's end, %"
      quarters={quarters}
      colors={colors}
      notes={chartNotes(
        [
          lead === "USDT" && second === "USDC"
            ? "Two issuers dominate. Tether leads in trading and in emerging-market dollar savings; USDC is the regulated choice for US institutions and payments firms."
            : `${lead} and ${second} are the two largest issuers, and their combined share is the main measure of how concentrated the market is.`,
          "Newer coins compete on yield or distribution: synthetic dollars pay holders a return from trading strategies, while coins from banks, payment firms and exchanges ride their parents' customer base.",
          "Issuer concentration is a risk in itself: a problem at either of the two largest would affect most of the market at once.",
        ],
        [
          `Watch ${second}'s share against ${lead}'s as stablecoin regulation takes effect in the US and Europe.`,
          "Watch whether any coin outside the two largest sustains a share above 5%.",
          "The narrative of a broadening market weakens if the two largest regain share whenever markets are stressed.",
        ],
        [
          `Each coin's month-end supply from DefiLlama divided by all stablecoins in circulation that month. The ${symbols.length} largest coins today are shown; everything else is Other.`,
          "A coin missing early on had not launched. Shares can differ slightly from the issuer table because the two come from different DefiLlama endpoints.",
        ],
      )}
      source={MARKET_SOURCE(data)}
    />
  );
}

function LargestCoins({ data }: { data: StablecoinMarketData }) {
  if (data.issuers.length < 5) return <Unavailable />;
  const [top] = data.issuers;
  const topShare = (top.supply_usd_bn / data.total_usd_bn) * 100;
  const fastest = data.issuers
    .filter((i) => i.change_30d_pct !== null && i.supply_usd_bn >= 1)
    .sort((a, b) => (b.change_30d_pct ?? 0) - (a.change_30d_pct ?? 0))[0];
  const rows: RankedRow[] = [
    ...data.issuers.map((i) => ({
      name: `${i.name} (${i.symbol})`,
      value: i.supply_usd_bn,
      label: usd(i.supply_usd_bn),
      details: [
        ["Share of total", pct((i.supply_usd_bn / data.total_usd_bn) * 100)],
        ["Change over 30 days", i.change_30d_pct === null ? "n/a" : signed(i.change_30d_pct)],
        ["Backing", i.mechanism],
        ["Chains", String(i.chain_count)],
      ] as [string, string][],
    })),
    ...(data.other_issuers.count
      ? [{ name: `${data.other_issuers.count} other coins`, value: data.other_issuers.supply_usd_bn, label: usd(data.other_issuers.supply_usd_bn), muted: true }]
      : []),
  ];

  return (
    <RankedBarsCard
      title="The largest stablecoins"
      what={`${top.name} is ${pct(topShare)} of all stablecoins, at ${usd(top.supply_usd_bn)}.${
        fastest && fastest.change_30d_pct && fastest.change_30d_pct > 0
          ? ` Among coins over $1 billion, ${fastest.symbol} grew fastest over the past 30 days, ${signed(fastest.change_30d_pct)}.`
          : ""
      }`}
      unitLabel="Supply by stablecoin, US$ (hover for 30-day change, backing and chains)"
      rows={rows}
      notes={chartNotes(
        [
          "The ranking shows which distribution model is winning: exchange liquidity, regulated institutional use, yield, or a parent company's customers.",
          "30-day changes show momentum that the totals hide; a coin can be small but growing quickly from a new listing or integration.",
          "The number of chains a coin is on is a rough measure of how widely it can be used.",
        ],
        [
          "Watch coins from payments firms and banks for growth beyond their own platforms.",
          "Watch synthetic, yield-bearing dollars, whose supply tends to rise and fall with crypto funding rates.",
          "The narrative weakens if new entrants' growth comes from incentives that are later withdrawn.",
        ],
        [COVERAGE(data), "30-day change: supply today against supply 30 days ago, as reported by DefiLlama."],
      )}
      source={MARKET_SOURCE(data)}
    />
  );
}

function Backing({ data }: { data: StablecoinMarketData }) {
  if (data.backing.length < 2) return <Unavailable />;
  const fiat = data.backing.find(([name]) => name === "Fiat-backed");
  const crypto = data.backing.find(([name]) => name === "Crypto-backed");
  const rows: RankedRow[] = data.backing.map(([name, bn]) => ({
    name,
    value: bn,
    label: usd(bn),
    muted: name === "Other",
    details: [["Share of total", pct((bn / data.total_usd_bn) * 100)]] as [string, string][],
  }));

  return (
    <RankedBarsCard
      title="How stablecoins are backed"
      what={`${fiat ? `Fiat-backed coins, which hold cash and Treasury bills, are ${pct((fiat[1] / data.total_usd_bn) * 100)} of supply.` : ""}${
        crypto ? ` Crypto-backed and synthetic coins are ${pct((crypto[1] / data.total_usd_bn) * 100)}.` : ""
      }`}
      unitLabel="Stablecoin supply by type of backing, US$"
      rows={rows}
      notes={chartNotes(
        [
          "Fiat-backed coins are claims on an issuer holding cash and short-term government debt; their risk is the issuer and its banks.",
          "Crypto-backed coins hold crypto collateral or run hedged trading positions; their risk is the collateral falling or the hedge failing, and they are the ones that can pay a native yield.",
          "Algorithmic coins with little collateral are a small share after past failures.",
        ],
        [
          "Watch the crypto-backed share: it rises when on-chain yields are high and falls in stress.",
          "Watch how new stablecoin laws treat yield-bearing and crypto-backed coins, which could cap their growth in regulated markets.",
          "The narrative of decentralised money weakens if almost all growth stays fiat-backed.",
        ],
        [COVERAGE(data), "Types of backing are DefiLlama's peg mechanism classification for each coin."],
      )}
      source={MARKET_SOURCE(data)}
    />
  );
}

function Chains({ data }: { data: StablecoinMarketData }) {
  if (data.chains.length < 5) return <Unavailable />;
  const [first, second] = data.chains;
  const topTwo = ((first[1] + second[1]) / data.total_usd_bn) * 100;
  const rows: RankedRow[] = [
    ...data.chains.map(([name, bn]) => ({
      name,
      value: bn,
      label: usd(bn),
      details: [["Share of total", pct((bn / data.total_usd_bn) * 100)]] as [string, string][],
    })),
    ...(data.other_chains.count
      ? [{ name: `${data.other_chains.count} other chains`, value: data.other_chains.supply_usd_bn, label: usd(data.other_chains.supply_usd_bn), muted: true }]
      : []),
  ];

  return (
    <RankedBarsCard
      title="Where stablecoins live"
      what={`${first[0]} holds ${usd(first[1])} of stablecoins and ${second[0]} ${usd(second[1])}, together ${pct(topTwo)} of supply.`}
      unitLabel="Stablecoins held on each blockchain, US$"
      rows={rows}
      notes={chartNotes(
        [
          "Chains compete for stablecoins because stablecoins bring trading, lending and payment activity, and the fees that come with it.",
          "Ethereum holds most of the supply used in on-chain finance; Tron's supply is mostly Tether used for low-cost transfers, especially in emerging markets.",
          "Newer chains and exchange-run networks are trying to win a share of payments and trading flows.",
        ],
        [
          "Watch the share outside the two largest chains, a measure of how competitive stablecoin settlement is becoming.",
          "Watch for issuers launching their own chains, which could pull supply away from general-purpose networks.",
          "The narrative of payments moving on-chain weakens if growth stays concentrated on trading venues.",
        ],
        [
          COVERAGE(data),
          "Supply by chain is what DefiLlama counts as circulating on each chain; bridged coins count on the chain where they are held.",
        ],
      )}
      source={MARKET_SOURCE(data)}
    />
  );
}

function latestStablecoinsReport() {
  const [latest] = allReports()
    .filter((r) => r.series === "stablecoins-report")
    .sort((a, b) => b.year - a.year || MONTHS.indexOf(b.month) - MONTHS.indexOf(a.month));
  return latest
    ? {
        href: `/reports/${makeSlug("stablecoins-report", latest.month, latest.year)}`,
        title: seriesMeta["stablecoins-report"].label,
        date: `${latest.month} ${latest.year}`,
      }
    : null;
}

export default async function StablecoinsPage() {
  const [market, supply] = await Promise.all([
    fetchSignalMetadata<StablecoinMarketData>("stablecoin_market"),
    fetchSignalMetadata<StablecoinSupplyData>("stablecoin_supply"),
  ]);
  const report = latestStablecoinsReport();

  return (
    <section>
      <h1 className="text-4xl mb-2" style={serif}>
        Stablecoins
      </h1>
      <p className="text-sm text-ink-3 mb-10">Stablecoin supply, issuers, backing and the chains they run on.</p>

      <h2 id="supply" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Supply
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        {supply ? <Supply data={supply} /> : <Unavailable what="stablecoin supply" />}
        {market ? <IssuerShare data={market} supply={supply} /> : <Unavailable />}
      </div>

      <h2 id="issuers" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Issuers &amp; Backing
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        {market ? (
          <>
            <LargestCoins data={market} />
            <Backing data={market} />
          </>
        ) : (
          <Unavailable />
        )}
      </div>

      <h2 id="chains" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Chains
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">{market ? <Chains data={market} /> : <Unavailable />}</div>

      {report && (
        <div className="mt-12">
          <h2 className="text-2xl mb-4" style={serif}>
            Latest research
          </h2>
          <article className="border-t border-line py-4">
            <p className="text-sm text-ink-3">{report.date}</p>
            <Link href={report.href} className="hover:text-accent underline underline-offset-4">
              {report.title}
            </Link>
          </article>
        </div>
      )}
    </section>
  );
}
