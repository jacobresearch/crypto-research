import type { Metadata } from "next";
import Link from "next/link";
import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import RankedBarsCard, { type RankedRow } from "@/components/RankedBarsCard";
import { formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import type { TokenizationData } from "@/lib/tokenization";
import { allReports, makeSlug, seriesMeta } from "@/app/reports/data";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Tokenization — Market Intelligence — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const pct = (v: number) => `${Math.round(v)}%`;
const signed = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(1)}%`;
const usd = (bn: number) => (bn >= 1 ? `$${bn.toFixed(bn >= 10 ? 1 : 2)}B` : `$${Math.round(bn * 1000)}M`);
const monthName = (m: string) => formatMonth(`${m}-01`);
const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

const SOURCE = (data: TokenizationData) => ({ label: "CoinGecko, Tokenized Assets category", href: data.source });
const COVERAGE = (data: TokenizationData) =>
  `Market value of the tokens in CoinGecko's Tokenized Assets category (${data.token_count} worth over $1 million each): tokens backed by Treasury and money market funds, private credit, gold and other commodities, stocks, ETFs and real estate. Stablecoins are not included.`;

function Unavailable() {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the tokenization data right now. Please check back shortly.
    </p>
  );
}

function MarketSize({ data }: { data: TokenizationData }) {
  const months = Object.keys(data.history).sort();
  if (months.length < 6) return <Unavailable />;
  const first = months[0];
  const latest = months[months.length - 1];
  const growth = (data.history[latest] / data.history[first] - 1) * 100;
  const [top] = data.tokens;
  const topShare = (top.market_cap_usd_bn / data.total_usd_bn) * 100;

  return (
    <MonthlyLinesCard
      title="Tokenized assets on-chain"
      what={`Tokenized real-world assets were worth ${usd(data.total_usd_bn)} on ${day(data.as_of)}. The ${data.history_tokens} largest with a year of history went from ${usd(
        data.history[first],
      )} at the end of ${monthName(first)} to ${usd(data.history[latest])} at the end of ${monthName(latest)}, ${signed(growth)}.`}
      unitLabel={`Market value at each month end of the ${data.history_tokens} largest tokens, US$ billions`}
      unit="usdBillions"
      series={[{ name: "Largest tokens", color: "var(--chart-1)", strong: true, data: data.history }]}
      notes={chartNotes(
        [
          `Whether growth is broad or comes from a few large products is what the charts below show. The largest single token, ${top.name}, is ${pct(topShare)} of the total.`,
          "Tokenized Treasury and money market funds pay a yield that follows short-term interest rates, so lower rates would test how much of the demand is for yield and how much for on-chain settlement and collateral.",
          "Values are market values in US dollars, so tokenized gold and stocks rise and fall with their prices as well as with new issuance.",
        ],
        [
          "Watch whether growth continues as interest rates fall.",
          "Watch stocks and ETFs, the newest asset classes, for whether tokenization is moving beyond funds and credit.",
          "The narrative weakens if the total stalls while the number of tokens keeps rising, which would mean new products are splitting existing demand rather than adding to it.",
        ],
        [
          ...(data.category_changes ?? []).map(
            (c) =>
              `On ${day(c.date)} CoinGecko removed ${c.removed.map((r) => `${r.name} (${usd(r.usd_bn)})`).join(", ")} from its tokenized assets category, so the total is lower from that date. This reflects a change in what CoinGecko counts, not a fall in the market.`,
          ),
          COVERAGE(data),
          `The line sums month-end values of the ${data.history_tokens} largest tokens that have a full year of history, which hold ${pct(
            data.history_coverage_pct,
          )} of today's total. Newer tokens are left out so every month compares the same tokens. The current month is left out until it ends.`,
        ],
      )}
      source={SOURCE(data)}
    />
  );
}

function AssetClasses({ data }: { data: TokenizationData }) {
  if (data.classes.length < 4) return <Unavailable />;
  const [lead, second] = data.classes;
  const rows: RankedRow[] = data.classes.map(([name, bn]) => ({
    name,
    value: bn,
    label: usd(bn),
    details: [["Share of total", pct((bn / data.total_usd_bn) * 100)]] as [string, string][],
  }));
  const stocks = data.classes.find(([n]) => n === "Stocks");

  return (
    <RankedBarsCard
      title="What is being tokenized"
      what={`${lead[0]} is the largest asset class, at ${usd(lead[1])}, followed by ${second[0].toLowerCase()} at ${usd(second[1])}.${
        stocks ? ` Tokenized stocks are worth ${usd(stocks[1])}.` : ""
      }`}
      unitLabel="Market value of tokenized assets by asset class, US$"
      rows={rows}
      notes={chartNotes(
        [
          "Funds and credit came first because they are simple to tokenize: one fund or loan pool, one token, with yield paid on-chain.",
          "Stocks and ETFs are newer and depend on regulation and exchange access, so their share is the clearest read on whether tokenization reaches mainstream investing.",
          "Gold has the longest on-chain history and changes most with its price.",
        ],
        [
          "Watch tokenized stocks and ETFs as a share of the total.",
          "Watch private credit for concentration in a few large issuers, which makes the class more fragile than its size suggests.",
          "The narrative weakens if growth stays concentrated in one asset class.",
        ],
        [
          COVERAGE(data),
          "Asset classes are CoinGecko's own categories. A token can sit in more than one, such as a money market fund that also counts as Treasuries, so the classes do not add up to the total.",
          "Other commodities is commodities minus gold.",
        ],
      )}
      source={SOURCE(data)}
    />
  );
}

function LargestTokens({ data }: { data: TokenizationData }) {
  if (data.tokens.length < 5) return <Unavailable />;
  const shown = data.tokens.reduce((s, t) => s + t.market_cap_usd_bn, 0);
  const rest = data.total_usd_bn - shown;
  const [top] = data.tokens;
  const topShare = (top.market_cap_usd_bn / data.total_usd_bn) * 100;
  const top5Share = (data.tokens.slice(0, 5).reduce((s, t) => s + t.market_cap_usd_bn, 0) / data.total_usd_bn) * 100;
  const rows: RankedRow[] = [
    ...data.tokens.map((t) => ({
      name: `${t.name} (${t.symbol})`,
      value: t.market_cap_usd_bn,
      label: usd(t.market_cap_usd_bn),
      details: [["Share of total", pct((t.market_cap_usd_bn / data.total_usd_bn) * 100)]] as [string, string][],
    })),
    ...(rest > 0 ? [{ name: `${data.token_count - data.tokens.length} other tokens`, value: rest, label: usd(rest), muted: true }] : []),
  ];

  return (
    <RankedBarsCard
      title="The largest tokenized assets"
      what={`${top.name} is the largest tokenized asset, ${pct(topShare)} of the total. The five largest make up ${pct(top5Share)}.`}
      unitLabel="Market value by token, US$"
      rows={rows}
      notes={chartNotes(
        [
          `The market is concentrated: the five largest tokens are ${pct(top5Share)} of the total, so one large product launching or redeeming moves the whole market.`,
          topShare > 30
            ? `${top.name} alone is ${pct(topShare)} of the total, so the market's size depends heavily on how one product is counted.`
            : "No single token dominates, which makes the total a better read on broad adoption.",
          "Issuers range from traditional asset managers tokenizing their own funds to crypto-native platforms that issue or wrap assets, and the ranking shows which is winning distribution.",
        ],
        [
          "Watch the share held by the five largest: a falling share would mean the market is broadening.",
          "Watch for traditional asset managers' funds climbing the ranking.",
          "The narrative weakens if growth comes mainly from products used as collateral within crypto, rather than held by new investors.",
        ],
        [COVERAGE(data), "Market value: CoinGecko's market capitalisation for each token, in US dollars."],
      )}
      source={SOURCE(data)}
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

export default async function TokenizationPage() {
  const data = await fetchSignalMetadata<TokenizationData>("tokenized_assets");
  const report = latestStablecoinsReport();

  return (
    <section>

      <h2 id="market-size" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Market Size
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">{data ? <MarketSize data={data} /> : <Unavailable />}</div>

      <h2 id="assets" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Assets &amp; Issuers
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        {data ? (
          <>
            <AssetClasses data={data} />
            <LargestTokens data={data} />
          </>
        ) : (
          <Unavailable />
        )}
      </div>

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
