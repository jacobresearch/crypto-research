import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Media — Jacob Joseph",
  description: "Interviews, research videos and press coverage featuring Jacob Joseph.",
};

const formats = ["Press", "Research videos", "Podcasts"] as const;

type Appearance = {
  format: (typeof formats)[number];
  title: string;
  publisher: string;
  /** ISO date, YYYY-MM-DD, or YYYY-MM when the day is unknown. */
  date: string;
  url: `https://${string}`;
  /** Jacob’s own words, verbatim. Items with a quote are featured first. */
  quote?: string;
};

// Only add cleared, published appearances with a direct source link.
const appearances: Appearance[] = [
  {
    format: "Press",
    title: "Binance’s Spot Crypto Market Share Drops to Lowest Level Since January 2021",
    publisher: "Bloomberg",
    date: "2026-01-14",
    url: "https://www.bloomberg.com/news/articles/2026-01-14/binance-s-spot-crypto-trading-market-share-falls-to-lowest-since-early-2021",
    quote: "… less like a temporary swing and more like a broader shift in market structure.",
  },
  {
    format: "Press",
    title: "Bitcoin is down nearly 30% from its record high — history shows that’s normal",
    publisher: "CNBC Africa",
    date: "2025-12-04",
    url: "https://www.cnbcafrica.com/2025/bitcoin-is-down-nearly-30-from-its-record-high-history-shows-thats-normal",
    quote: "Looking at previous cycles, volatility of this magnitude appears consistent with long-term trends.",
  },
  {
    format: "Press",
    title: "Hyperliquid airdrop farming drives 84% token surge — here’s three other factors driving the price",
    publisher: "DL News",
    date: "2025-05-29",
    url: "https://www.dlnews.com/articles/defi/hyperliquid-airdrop-farming-among-factors-driving-hype-token/",
    quote: "This buyback programme reduces the token supply and may influence market dynamics by alleviating potential sell pressure.",
  },
  {
    format: "Press",
    title: "XRP ETFs seen luring up to $8bn. Bitwise, JPMorgan and three other experts weigh in",
    publisher: "DL News",
    date: "2025-02-27",
    url: "https://www.dlnews.com/articles/snapshot/xrp-etf-inflow-predictions-from-jpmorgan-bitwise/",
    quote: "This is likely to result in a surge in price if prior examples of Bitcoin and Ethereum ETF approvals are to be taken into account.",
  },
  {
    format: "Press",
    title: "XRP ETFs seen luring $800m in first week. But will they get approved?",
    publisher: "DL News",
    date: "2025-02-18",
    url: "https://www.dlnews.com/articles/markets/xrp-etf-will-attract-800m-inflows-if-sec-approves/",
    quote: "This is likely to result in a surge in price if prior examples of Bitcoin and Ethereum ETF approvals are to be taken into account.",
  },
  {
    format: "Press",
    title: "Bitcoin Prices Reach Fresh High Above $105,000 As Strong Fundamentals Fuel Gains",
    publisher: "Forbes",
    date: "2024-12-16",
    url: "https://www.forbes.com/sites/digital-assets/2024/12/16/bitcoin-prices-reach-fresh-high-above-105000-as-strong-fundamentals-fuel-gains/",
  },
  {
    format: "Press",
    title: "Crypto Trading on Centralized Exchanges Soars to $10 Trillion in November",
    publisher: "BeInCrypto",
    date: "2024-12",
    url: "https://beincrypto.com/ccdata-centralized-exchange-10-trillion/",
  },
  {
    format: "Press",
    title: "Dip in trading at Binance and other major crypto exchanges confounds experts",
    publisher: "Cointelegraph",
    date: "2024-10-10",
    url: "https://cointelegraph.com/news/trading-binance-cexs-crypto",
    quote: "Crypto.com’s recent rise seems to be an outlier, likely due to the onboarding of new institutional clients and advanced retail participants.",
  },
  {
    format: "Press",
    title: "Bitcoin tends to recover after geopolitical shocks like Iran. Here’s when BlackRock sees a price rebound",
    publisher: "DL News",
    date: "2024-10-02",
    url: "https://www.dlnews.com/articles/markets/why-bitcoin-price-will-rebound-in-60-days-says-blackrock/",
    quote: "As Bitcoin adoption grows and it is increasingly viewed beyond its speculative nature, it has the potential to evolve into a global monetary alternative or a distinct portfolio diversifier, as noted in BlackRock’s latest report.",
  },
  {
    format: "Press",
    title: "Weeks After Ether ETF Debut, ETH Market Liquidity Has Dropped by 20%",
    publisher: "CoinDesk",
    date: "2024-09-06",
    url: "https://www.coindesk.com/markets/2024/09/06/weeks-after-ether-etf-debut-eth-market-liquidity-has-dropped-by-20",
    quote: "Although the market liquidity for ETH pairs on centralized exchanges remains greater than what was at the beginning of the year, the liquidity has dropped by nearly 45% since its peak in June.",
  },
  {
    format: "Press",
    title: "MicroStrategy Cash Flow Raises Some Eyebrows Amid Bitcoin Rally",
    publisher: "Bloomberg via Yahoo Finance",
    date: "2024-08-01",
    url: "https://finance.yahoo.com/news/microstrategy-cash-flow-raises-eyebrows-130000191.html",
    quote: "The likelihood of MicroStrategy or Michael Saylor selling their Bitcoin holdings seems very low if Michael Saylor’s public statements prove to be true.",
  },
  {
    format: "Press",
    title: "Ethereum ETFs are live. Here’s how the next few months will play out",
    publisher: "DL News",
    date: "2024-07-26",
    url: "https://www.dlnews.com/articles/snapshot/what-will-ethereum-etfs-mean-for-ether-price-and-solana-etfs/",
  },
  {
    format: "Press",
    title: "Will Bitcoin bounce back? Here’s where five experts see the price heading next",
    publisher: "DL News",
    date: "2024-07-05",
    url: "https://www.dlnews.com/articles/markets/experts-on-bitcoin-price-as-mt-gox-and-germany-trigger-slump/",
  },
  {
    format: "Press",
    title: "Mt. Gox begins repaying bitcoin to creditors a decade after exchange’s collapse. What it means",
    publisher: "CNBC",
    date: "2024-07-05",
    url: "https://www.cnbc.com/2024/07/05/mt-gox-begins-repaying-bitcoin-to-creditors-a-decade-on-from-collapse.html",
    quote: "A healthy part of the creditors are likely to take a 10% haircut on their holdings to receive the repayment early, and not all holdings are set to be liquidated on the open market, reducing the overall selling pressure.",
  },
  {
    format: "Press",
    title: "Ethereum ETFs will see $500m in inflows in their first week — analyst says",
    publisher: "DL News",
    date: "2024-07-02",
    url: "https://www.dlnews.com/articles/markets/ethereum-etfs-will-see-500m-in-inflows-says-okx-cco-lennix-lai/",
  },
  {
    format: "Press",
    title: "Collapsed bitcoin exchange Mt. Gox is about to unload $9 billion of coins onto the market. Here’s what it means",
    publisher: "CNBC",
    date: "2024-07-01",
    url: "https://www.cnbc.com/2024/07/01/mt-gox-about-to-unload-9-billion-of-bitcoin-what-it-means-for-btc.html",
    quote: "A healthy part of the creditors are likely to take a 10% haircut on their holdings to receive the repayment early, and not all holdings are set to be liquidated on the open market, reducing the overall selling pressure.",
  },
  {
    format: "Press",
    title: "Nasdaq just notched its seventh straight record high — why hasn’t Bitcoin budged?",
    publisher: "DL News",
    date: "2024-06-20",
    url: "https://www.dlnews.com/articles/markets/why-isnt-bitcoin-following-nasdaqs-uptrend/",
    quote: "The market needs the current cooling period or price consolidation before we see the typical rapid price expansion of Bitcoin and other digital assets.",
  },
  {
    format: "Press",
    title: "When can consumers buy Ethereum ETFs? Markets flash a $240m clue",
    publisher: "DL News",
    date: "2024-06-04",
    url: "https://www.dlnews.com/articles/markets/markets-give-clues-to-when-an-ethereum-etf-will-launch/",
  },
  {
    format: "Press",
    title: "Why Ethereum ETFs will see $3.9bn inflows in first 100 days",
    publisher: "DL News",
    date: "2024-06-03",
    url: "https://www.dlnews.com/articles/snapshot/ethereum-etfs-could-see-39-billion-dollars-in-first-100-days/",
    quote: "Drawing parallels from the netflows of spot Bitcoin ETFs in the US during their initial 100 days, we estimate a potential inflow of $3.9 billion for the US spot Ethereum ETFs.",
  },
  {
    format: "Press",
    title: "Ethereum to $5,000? Nine experts on how the ETF approval will impact prices",
    publisher: "DL News",
    date: "2024-06-03",
    url: "https://www.dlnews.com/articles/markets/experts-on-ether-price-after-ethereum-etf-launch/",
  },
  {
    format: "Press",
    title: "Bloomberg Reveals Reasons Behind Bitcoin, ETH, SOL, XRP, SHIB Prices Crash",
    publisher: "CoinGape",
    date: "2024-05-10",
    url: "https://coingape.com/bloomberg-reveals-what-caused-bitcoin-eth-sol-xrp-shib-prices-to-crash/",
    quote: "Consistent with patterns observed in the last two cycles, trading activity on centralized exchanges typically slows in the two months following the Bitcoin halving event.",
  },
  {
    format: "Press",
    title: "Memecoin Mania Drives Solana Toward All-Time Highs",
    publisher: "Bloomberg",
    date: "2024-03-18",
    url: "https://www.bloomberg.com/news/articles/2024-03-18/slerf-snap-memecoin-mania-drives-solana-toward-all-time-highs",
  },
  {
    format: "Press",
    title: "Bitcoin Breaks Through $60,000 As ‘Sustained Momentum’ Fuels Latest Gains",
    publisher: "Forbes",
    date: "2024-02-28",
    url: "https://www.forbes.com/sites/digital-assets/2024/02/28/bitcoin-breaks-through-60000-as-sustained-momentum-fuels-latest-gains/",
  },
  {
    format: "Press",
    title: "‘The Bitcoin Bulls Are Back’ As Cryptocurrency Rallies 12% To Fresh 2-Year High",
    publisher: "Forbes",
    date: "2024-02-27",
    url: "https://www.forbes.com/sites/digital-assets/2024/02/27/the-bitcoin-bulls-are-back-as-cryptocurrency-rallies-12-to-fresh-2-year-high/",
  },
  {
    format: "Press",
    title: "The winners and losers as stablecoin volume crosses $1tn",
    publisher: "DL News",
    date: "2024-02-22",
    url: "https://www.dlnews.com/articles/markets/the-winners-and-losers-as-stablecoin-volume-crosses-1tn/",
    quote: "Acting as a bridge between traditional finance and the digital asset sector, a rise in the supply of stablecoins is often followed by higher trading activity.",
  },
  {
    format: "Press",
    title: "Fund giants seeking Bitcoin ETF nod warned Coinbase may be ‘too small’ to prevent fraud",
    publisher: "DL News",
    date: "2024-01-16",
    url: "https://www.dlnews.com/articles/markets/blackrock-warned-coinbase-size-cannot-prevent-bitcoin-fraud/",
    quote: "Regardless of whether the volumes are too small to be material in preventing fraud, the largest players in the space seem to be turning to Coinbase for surveillance-sharing agreements.",
  },
  {
    format: "Press",
    title: "One year after FTX imploded, here’s how crypto is changing",
    publisher: "Bloomberg via Yahoo Finance",
    date: "2023-11-11",
    url: "https://sg.finance.yahoo.com/news/one-year-after-ftx-imploded-heres-how-crypto-is-changing-032019984.html",
    quote: "Regulatory bodies have intensified their oversight of centralized exchanges since the collapse of FTX.",
  },
  {
    format: "Press",
    title: "Crypto Delistings From Exchanges Are Already Running at a Record Pace This Year",
    publisher: "Bloomberg",
    date: "2023-10-24",
    url: "https://www.bloomberg.com/news/articles/2023-10-24/cryptocurrency-delistings-from-exchanges-are-running-at-a-record-pace-this-year",
    quote: "Eliminating fragmented liquidity offers a better trading experience to users by reducing the spread and slippage costs.",
  },
  {
    format: "Press",
    title: "Central banks want to look under crypto’s hood — Is this a positive sign?",
    publisher: "Cointelegraph",
    date: "2023-10-18",
    url: "https://cointelegraph.com/magazine/central-banks-crypto-s-hood-is-this-a-positive-sign",
    quote: "Presenting regulators with clear, insightful data is beneficial for the development of reasonable regulatory frameworks.",
  },
  {
    format: "Press",
    title: "Canadian crypto firms revamp themselves as bear market drags on",
    publisher: "The Logic",
    date: "2023-10-17",
    url: "https://thelogic.co/news/why-axis/canadian-crypto-firms-revamp-themselves-as-bear-market-drags-on/",
    quote: "Historical precedent shows that the asset class has weathered substantial adversities in the past and, with time, would likely continue to do so.",
  },
  {
    format: "Press",
    title: "Binance: One year on from FTX’s downfall",
    publisher: "Forkast",
    date: "2023-10-16",
    url: "https://forkast.news/binance-one-year-on-from-ftxs-downfall/",
    quote: "No entity, regardless of its size, is immune to failure, with FTX, Terra/Luna, and especially Mt. Gox — which accounted for nearly 70% of the bitcoin transactions back in 2014 — serving as poignant examples.",
  },
  {
    format: "Press",
    title: "Binance’s Spot Crypto Market Share Shrinks for a Seventh Consecutive Month",
    publisher: "Bloomberg",
    date: "2023-10-05",
    url: "https://www.bloomberg.com/news/articles/2023-10-05/binance-s-spot-crypto-market-share-shrinks-for-a-seventh-consecutive-month",
  },
  {
    format: "Press",
    title: "Binance’s Drop in Bitcoin Trading Volume Likely Tied to Zero-Fee Promotion Halt",
    publisher: "Bloomberg",
    date: "2023-09-21",
    url: "https://www.bloomberg.com/news/articles/2023-09-21/binance-s-drop-in-bitcoin-btc-trading-volume-is-likely-tied-to-zero-fee-halt",
  },
  {
    format: "Press",
    title: "Binance US CEO Departs as Crypto Platform Cuts Third of Staff",
    publisher: "Bloomberg",
    date: "2023-09-12",
    url: "https://www.bloomberg.com/news/articles/2023-09-12/binance-us-cuts-100-positions-as-crackdown-erodes-crypto-business",
  },
  {
    format: "Press",
    title: "Top Crypto News: Tether Reshaping the Crypto Stablecoin Landscape",
    publisher: "CoinDCX",
    date: "2023-09-04",
    url: "https://coindcx.com/blog/news/top-crypto-news-tether-reshaping-the-crypto-stablecoin-landscape-04-september-2023",
  },
  {
    format: "Press",
    title: "South Korean Exchange Upbit Surpasses Coinbase, OKX in July Trading Volume to Take No. 2 Spot for First Time",
    publisher: "CoinDesk",
    date: "2023-08-03",
    url: "https://www.coindesk.com/markets/2023/08/03/south-korean-exchange-upbit-surpasses-coinbase-okx-in-july-trading-volume-to-take-no-2-spot-for-first-time",
    quote: "This influx of volume, combined with the declining trading activity in other regions, has led to the increased dominance of Korean exchanges.",
  },
  {
    format: "Press",
    title: "Decentralized Exchange Uniswap Trading Volume Outpaces Coinbase for 4th Consecutive Month",
    publisher: "CoinDesk via Yahoo Finance",
    date: "2023-05-11",
    url: "https://finance.yahoo.com/news/decentralized-exchange-uniswap-trading-volume-192747664.html",
  },
  {
    format: "Press",
    title: "Bitcoin’s 66% rally this year could be just the beginning. It may surge past $50,000 as next year’s ‘halving’ slashes supply, analysts say",
    publisher: "Business Insider",
    date: "2023-04-24",
    url: "https://www.businessinsider.com/bitcoin-predictions-outlook-50k-halving-august-2024-cuts-supply-analysts-2023-4",
    quote: "If the collapse of FTX was indeed the bottom of this cycle, then history would suggest that we still have approximately 350 days of ‘accumulation’ before witnessing the characteristic post-halving breakout price action.",
  },
  {
    format: "Press",
    title: "Bitcoin ‘Halving’ Due Next Year Spurs Predictions of Rally in Token Past $50,000",
    publisher: "Bloomberg",
    date: "2023-04-23",
    url: "https://www.bloomberg.com/news/articles/2023-04-23/bitcoin-btc-halving-in-2024-spurs-predictions-of-rally-past-50-000",
    quote: "Bitcoin may once again reach a new all-time high in the future, however, it is unlikely to see the same growth as previous cycles due to increased market size and competition from other digital assets.",
  },
  {
    format: "Press",
    title: "Redemptions Rise to About $6 Billion From Circle Stablecoin",
    publisher: "Bloomberg",
    date: "2023-03-21",
    url: "https://www.bloomberg.com/news/articles/2023-03-21/redemptions-rise-to-about-6-billion-from-circle-usdc-stablecoin",
  },
  {
    format: "Press",
    title: "Binance continues to get more popular with Sam Bankman-Fried’s FTX out of the picture, despite increased regulatory scrutiny",
    publisher: "Business Insider",
    date: "2023-03-08",
    url: "https://www.businessinsider.com/binance-crypto-market-share-sam-bankman-frieds-ftx-investing-exchange-2023-3",
    quote: "Despite the recent criticism the exchange has received, market participants continue to take shelter on Binance under the premise that the largest exchange is seen as one of the safer trading venues.",
  },
  {
    format: "Press",
    title: "Binance Extends Market Share for Fourth Consecutive Month",
    publisher: "CoinDesk via Yahoo Finance",
    date: "2023-03-08",
    url: "https://finance.yahoo.com/news/binance-extends-market-share-fourth-110000412.html",
    quote: "It is one of the exchanges with the most trading pairs and services available.",
  },
  {
    format: "Press",
    title: "Bitcoin’s big month: Did US institutions prevail over Asian retail traders?",
    publisher: "Cointelegraph",
    date: "2023-02-03",
    url: "https://cointelegraph.com/magazine/bitcoin-s-big-month-did-us-institutions-prevail-over-asian-retail-traders",
    quote: "There is no way to confirm that U.S. markets are driven by institutional investors and Asian markets are driven by retail players since we don’t have data related to the identity of traders.",
  },
  {
    format: "Press",
    title: "Sam Bankman-Fried’s favored tokens, ‘Sam Coins’, have doubled in price as crypto market stages a comeback",
    publisher: "Business Insider",
    date: "2023-01-23",
    url: "https://www.businessinsider.com/sam-coins-bankman-fried-ftx-double-in-value-crypto-2023-1",
  },
  {
    format: "Press",
    title: "Plataforma de Binance muestra más temor tras colapso de este año",
    publisher: "Infobae",
    date: "2022-12-15",
    url: "https://www.infobae.com/america/agencias/2022/12/15/plataforma-de-binance-muestra-mas-temor-tras-colapso-de-este-ano/",
    quote: "Dado que Binance es la mayor bolsa cripto de derivados, es probable que el cierre de posiciones de los principales participantes institucionales del mercado, que ahora tienen aversión al riesgo, haya impulsado la caída.",
  },
  {
    format: "Press",
    title: "More Than 12,000 Crypto Coins Become Zombies in Market Slump",
    publisher: "Bloomberg via Investing.com",
    date: "2022-10-03",
    url: "https://uk.investing.com/news/cryptocurrency-news/more-than-12000-crypto-coins-become-zombies-in-market-slump-2769365",
    quote: "In the ongoing bear market, even good projects with utility will struggle to sustain their operations as they lose access to capital and funding.",
  },
  {
    format: "Press",
    title: "Ether is up 100% since its bottom in June, massively outperforming bitcoin",
    publisher: "CNBC",
    date: "2022-08-19",
    url: "https://www.cnbc.com/2022/08/19/ether-eth-price-outpaces-bitcoin-btc-as-ethereum-merge-nears.html",
    quote: "It is reasonable to believe Ethereum can still rally as we edge closer to the Merge.",
  },
  {
    format: "Press",
    title: "Coinbase’s Stock Rebound Obscures Market Share Loss to Peers",
    publisher: "Bloomberg",
    date: "2022-08-11",
    url: "https://www.bloomberg.com/news/articles/2022-08-11/coinbase-s-stock-rebound-obscures-market-share-loss-to-peers",
    quote: "… we expect that Coinbase will have to look for new avenues to capture new trading volumes.",
  },
  {
    format: "Press",
    title: "Bitcoin posts its worst quarter in more than a decade",
    publisher: "CNBC",
    date: "2022-06-30",
    url: "https://www.cnbc.com/2022/06/30/bitcoin-btc-on-track-for-its-worst-quarter-in-more-than-a-decade.html",
    quote: "This suggests that we could be in for a further drawdown period if the current poor macroeconomic conditions continue to persist.",
  },
  {
    format: "Press",
    title: "Global Stablecoin Adoption Points to Increased Dollarization",
    publisher: "Blockworks",
    date: "2022-06",
    url: "https://blockworks.com/news/global-stablecoin-adoption-points-to-increased-dollarization",
  },
];

const formatDate = (date: string) =>
  new Date(date).toLocaleDateString("en-GB", {
    day: date.length > 7 ? "numeric" : undefined,
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });

const FEATURED_COUNT = 10;

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

function AppearanceItem({ item }: { item: Appearance }) {
  return (
    <article className="border-t border-line py-6">
      {item.quote && (
        <blockquote className="text-xl leading-snug mb-3" style={serif} cite={item.url}>
          “{item.quote}”
        </blockquote>
      )}
      <p className="text-sm text-ink-3">
        {item.publisher} · <time dateTime={item.date}>{formatDate(item.date)}</time>
      </p>
      <a href={item.url} className="text-sm hover:text-accent underline underline-offset-4">{item.title}</a>
    </article>
  );
}

export default function MediaPage() {
  return (
    <div className="max-w-3xl mx-auto px-6 py-20">
      <h1 className="text-4xl mb-6" style={serif}>Media</h1>
      {appearances.length === 0 && (
        <p className="text-ink-2">
          For interview requests or questions about my research,{" "}
          <a className="underline underline-offset-4" href="/about">get in touch</a>.
        </p>
      )}
      {formats.map((format) => {
        const items = appearances
          .filter((item) => item.format === format)
          .sort((a, b) => b.date.localeCompare(a.date));
        if (items.length === 0) return null;

        // Feature the newest quoted items; everything else goes under "See more".
        // If two articles carry the same quote, only the earlier one is featured.
        const quoted = items.filter(
          (item, i) => item.quote && !items.slice(i + 1).some((older) => older.quote === item.quote),
        );
        const featured = (quoted.length > 0 ? quoted : items).slice(0, FEATURED_COUNT);
        const rest = items.filter((item) => !featured.includes(item));

        return (
          <section key={format} className="mt-12">
            <h2 className="text-2xl mb-4" style={serif}>{format}</h2>
            {featured.map((item) => <AppearanceItem item={item} key={item.url} />)}
            {rest.length > 0 && (
              <details className="group border-t border-line pt-6">
                <summary className="inline-block cursor-pointer list-none border border-line px-4 py-2 text-sm hover:text-accent [&::-webkit-details-marker]:hidden">
                  <span className="group-open:hidden">See more ({rest.length})</span>
                  <span className="hidden group-open:inline">See less</span>
                </summary>
                <div className="mt-6">
                  {rest.map((item) => <AppearanceItem item={item} key={item.url} />)}
                </div>
              </details>
            )}
          </section>
        );
      })}
    </div>
  );
}
