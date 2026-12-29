import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Media — Jacob Joseph",
  description: "Interviews, research videos and press coverage featuring Jacob Joseph.",
};

const formats = ["Press", "Research videos", "Podcasts"] as const;

// Only add cleared, published appearances with a direct source link.
const appearances: {
  format: (typeof formats)[number];
  title: string;
  publisher: string;
  /** ISO date, YYYY-MM-DD. */
  date: string;
  url: `https://${string}`;
}[] = [
  {
    format: "Press",
    title: "Binance’s Spot Crypto Market Share Drops to Lowest Level Since January 2021",
    publisher: "Bloomberg",
    date: "2026-01-14",
    url: "https://www.bloomberg.com/news/articles/2026-01-14/binance-s-spot-crypto-trading-market-share-falls-to-lowest-since-early-2021",
  },
  {
    format: "Press",
    title: "Bitcoin is down nearly 30% from its record high — history shows that’s normal",
    publisher: "CNBC Africa",
    date: "2025-12-04",
    url: "https://www.cnbcafrica.com/2025/bitcoin-is-down-nearly-30-from-its-record-high-history-shows-thats-normal",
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
    title: "Crypto Delistings From Exchanges Are Already Running at a Record Pace This Year",
    publisher: "Bloomberg",
    date: "2023-10-24",
    url: "https://www.bloomberg.com/news/articles/2023-10-24/cryptocurrency-delistings-from-exchanges-are-running-at-a-record-pace-this-year",
  },
  {
    format: "Press",
    title: "Canadian crypto firms revamp themselves as bear market drags on",
    publisher: "The Logic",
    date: "2023-10-17",
    url: "https://thelogic.co/news/why-axis/canadian-crypto-firms-revamp-themselves-as-bear-market-drags-on/",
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
    title: "Bitcoin’s 66% rally this year could be just the beginning. It may surge past $50,000 as next year’s ‘halving’ slashes supply, analysts say",
    publisher: "Business Insider",
    date: "2023-04-24",
    url: "https://www.businessinsider.com/bitcoin-predictions-outlook-50k-halving-august-2024-cuts-supply-analysts-2023-4",
  },
  {
    format: "Press",
    title: "Bitcoin ‘Halving’ Due Next Year Spurs Predictions of Rally in Token Past $50,000",
    publisher: "Bloomberg",
    date: "2023-04-23",
    url: "https://www.bloomberg.com/news/articles/2023-04-23/bitcoin-btc-halving-in-2024-spurs-predictions-of-rally-past-50-000",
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
  },
  {
    format: "Press",
    title: "Sam Bankman-Fried’s favored tokens, ‘Sam Coins’, have doubled in price as crypto market stages a comeback",
    publisher: "Business Insider",
    date: "2023-01-23",
    url: "https://www.businessinsider.com/sam-coins-bankman-fried-ftx-double-in-value-crypto-2023-1",
  },
];

const formatDate = (date: string) =>
  new Date(date).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });

export default function MediaPage() {
  const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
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
        const items = appearances.filter((item) => item.format === format)
          .sort((a, b) => b.date.localeCompare(a.date));
        return items.length > 0 && (
          <section key={format} className="mt-12">
            <h2 className="text-2xl mb-4" style={serif}>{format}</h2>
            {items.map((item) => (
              <article className="border-t border-line py-5" key={item.url}>
                <p className="text-sm text-ink-3 mb-2">{item.publisher} · <time dateTime={item.date}>{formatDate(item.date)}</time></p>
                <a href={item.url} className="hover:text-accent underline">{item.title}</a>
              </article>
            ))}
          </section>
        );
      })}
    </div>
  );
}
