// Coinbase business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const COIN: StockAnalysis = {
  ticker: "COIN",
  name: "Coinbase",
  asOf: "2 January 2027",
  summary:
    "The largest US-listed crypto exchange, now trying to become an 'everything exchange'. Revenue fell 35% year on year in Q3 2026 to $1.22bn as crypto trading slumped, but nearly half now comes from subscriptions and services (USDC income, custody, staking, Coinbase One) and its prediction markets passed $200m of annualised revenue. It owns the Base network and issues tokenized stocks outside the US.",
  stats: [
    { label: "Revenue, Q3 2026", value: "$1.22B", note: "−35% year on year" },
    { label: "Subscription and services", value: "49%", note: "Share of net revenue" },
    { label: "Trading volume market share", value: "10.7%", note: "Fourth straight quarterly gain" },
    { label: "Cash and equivalents", value: "$8.6B", note: "30 September 2026" },
  ],
  sections: [
    {
      id: "business",
      title: "Business model and revenue streams",
      paras: [
        "Transaction revenue, mainly retail trading fees, was $590m in Q3 2026, down 44% year on year. Subscription and services revenue was $570m, down 20%: it includes Coinbase's share of interest on USDC reserves, custody and prime services, staking and the Coinbase One subscription.",
        "GAAP net income of $719m was mostly gains on its own crypto investments; adjusted EBITDA was $333m, its 15th straight positive quarter. The shift of trading toward derivatives and prediction markets partly offset the fall in spot volumes.",
      ],
    },
    {
      id: "moat",
      title: "Competitive advantages and the moat",
      paras: [
        "Coinbase's advantages are regulatory standing in the US, trust, custody for most US spot crypto ETFs, and its economic share of USDC. It gained trading share for four straight quarters to 10.7%.",
        "Retail trading is a price-competitive business: Robinhood, Kraken and brokers undercut fees, and on-chain venues such as Hyperliquid lead in derivatives. The USDC income depends on Circle's reserve rate and on the partnership terms.",
      ],
    },
    {
      id: "tokenization",
      title: "Tokenization and Base",
      paras: [
        "Coinbase issues tokenized stocks on Base for non-US investors through an Abu Dhabi entity; cumulative trading passed $11bn by December 2026 and it added tokens tracking BlackRock iShares ETFs. Base hosts the collateral market where Aave accepts these tokens. See the Coinbase tokenized equities profile for the detail.",
      ],
    },
    {
      id: "expansion",
      title: "Where it can realistically expand",
      bullets: [
        "Derivatives and prediction markets, the fastest-growing lines in 2026.",
        "Stablecoin payments and USDC balances held on its platform.",
        "Tokenized stocks and, if US rules allow, tokenized equities for US users.",
        "International licences, including its Abu Dhabi hub.",
      ],
    },
    {
      id: "swot",
      title: "SWOT",
      swot: {
        strengths: ["Regulated US leader", "Half of revenue from subscriptions and services", "Strong cash position"],
        weaknesses: ["Revenue falls sharply with crypto prices", "Operating margin fell to about 5% in Q3"],
        opportunities: ["Prediction markets and derivatives", "Tokenized equities", "Payments on Base"],
        threats: ["Fee competition", "Falling rates cut USDC income", "Long crypto downturn"],
      },
    },
    {
      id: "management",
      title: "Management and execution",
      paras: [
        "Brian Armstrong founded and leads the company; the team has cut costs (operating expenses fell 13% quarter on quarter in Q3) while launching products. Guidance for full-year 2026 adjusted expenses was narrowed to $4.15bn to $4.30bn.",
      ],
    },
    {
      id: "risks",
      title: "The biggest risks",
      bullets: [
        "Crypto volumes: transaction revenue fell 44% year on year.",
        "Interest rates and USDC terms.",
        "Regulation of prediction markets and tokenized securities.",
        "Security incidents.",
      ],
    },
    {
      id: "bear-thesis",
      title: "The strongest case against the business",
      paras: [
        "Coinbase is still a cyclical retail broker whose diversification is itself tied to crypto: USDC income, staking and custody all fall with crypto prices and rates. The counterpoint is that it has stayed profitable on an adjusted basis through a severe downturn and is gaining share.",
      ],
    },
    {
      id: "scores",
      title: "Business scorecard",
      scores: [
        ["Business quality", 7, "Diversified but cyclical"],
        ["Economic moat", 6, "Regulation and trust"],
        ["Management", 7, "Cost discipline, product pace"],
        ["Financial health", 8, "$8.6B cash"],
        ["Growth potential", 7, "Derivatives, prediction markets, tokenization"],
        ["Disruption resistance", 6, "On-chain venues and brokers"],
      ],
    },
  ],
  sources: [
    { label: "Coinbase Q3 2026 earnings (Coinbase investor relations)", href: "https://investor.coinbase.com/news/news-details/2026/Coinbase-Q3-2026-Earnings-Show-All-time-high-Coinbase-One-Subscribers-and-Prediction-Markets-Surpassing-200-Million-in-Annualized-Revenue/default.aspx" },
    { label: "Coinbase Q3 2026 earnings summary (Quartr)", href: "https://quartr.com/events/coinbase-global-coin-q3-2026_3erzpY06" },
    { label: "Coinbase posts $719M Q3 net income (Quiver Quantitative)", href: "https://www.quiverquant.com/news/Coinbase%2BPosts%2B%24719%2BMillion%2BQ3%2BNet%2BIncome%2Bon%2B%241.2%2BBillion%2BRevenue" },
    { label: "Coinbase launches tokens tracking iShares ETFs on Base (The Block, 16 December 2026)", href: "https://theblock.co/news/markets/2026-12-16-coinbase-tokenized-blackrock-ishares-etfs-base-455714" },
  ],
};
