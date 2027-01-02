// Strategy business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const MSTR: StockAnalysis = {
  ticker: "MSTR",
  name: "Strategy",
  asOf: "2 January 2027",
  summary:
    "Strategy, formerly MicroStrategy, is a small software company that has become a bitcoin holding vehicle: it owns 855,000 bitcoin, about 4% of supply, bought for about $64.4bn with shares, convertible debt and high-yield preferred stock. Its results swing with the bitcoin price under fair-value accounting. In 2026 the model came under strain: bitcoin fell below its average cost, it sold some bitcoin to pay preferred dividends and buy back preferred stock, and bitcoin per share fell.",
  stats: [
    { label: "Bitcoin held", value: "855,000", note: "27 December 2026" },
    { label: "Average cost per bitcoin", value: "$75,340", note: "Total about $64.4B" },
    { label: "USD assets", value: "$4.8B", note: "For dividends and interest" },
    { label: "Software revenue, Q3 2026", value: "$125M", note: "−3% year on year" },
  ],
  sections: [
    {
      id: "business",
      title: "Business model",
      paras: [
        "Strategy raises money by selling common shares, convertible notes and several series of preferred stock (STRC, STRF, STRK, STRD) and uses it to buy bitcoin. Its aim is to grow bitcoin per share. The software business is small: $125m of revenue in Q3 2026.",
        "Under fair-value accounting, Q3 net income was $19.5bn because bitcoin rose in the quarter, but the first nine months showed a $1.23bn net loss. Preferred dividends were $420m in Q3 alone.",
      ],
    },
    {
      id: "moat",
      title: "What gives it an edge",
      paras: [
        "Its edge is access to capital markets: it built the largest bitcoin treasury and a family of preferred stocks that investors buy for yield. That only works while investors pay a premium for its shares over the bitcoin it holds; by December the premium was close to zero, making new share sales barely useful for adding bitcoin per share.",
      ],
    },
    {
      id: "balance-sheet",
      title: "Balance sheet and obligations",
      paras: [
        "Strategy reports about $6.7bn of debt and about $11.6bn to $11.9bn of preferred stock, with annual interest and dividends of about $1.3bn. It holds a USD reserve, $4.8bn at the end of December, to cover those payments. In Q3 it sold 5,552 bitcoin, partly to fund dividends, and in Q4 it spent most of its share-sale proceeds buying back STRC preferred stock.",
      ],
      table: {
        caption: "Capital structure, December 2026 (US$ billions)",
        head: ["Item", "Amount"],
        rows: [
          ["Bitcoin at cost", "64.4"],
          ["Debt", "6.7"],
          ["Preferred stock (notional)", "11.6–11.9"],
          ["USD assets", "4.8"],
          ["Annual interest and preferred dividends", "About 1.3"],
        ],
        note: "Strategy 8-K filings and company dashboard, December 2026. Preferred range reflects dashboard snapshots on different days.",
      },
    },
    {
      id: "swot",
      title: "SWOT",
      swot: {
        strengths: ["Largest corporate bitcoin holder", "Proven access to capital markets", "Cash reserve covering about three years of payments"],
        weaknesses: ["Bitcoin held below cost at December prices", "Bitcoin per share fell in 2026", "Large fixed payments on preferred stock"],
        opportunities: ["A bitcoin recovery restores the share premium", "Demand for bitcoin-backed credit products"],
        threats: ["Long bitcoin downturn forcing more sales", "Premium staying near zero", "Rising preferred yields"],
      },
    },
    {
      id: "management",
      title: "Management and control",
      paras: [
        "Executive chairman Michael Saylor sets the strategy and controls the company through high-vote shares. The chief financial officer stepped down around the Q3 results. Management has adapted quickly (daily dividend accrual, preferred buybacks, the USD reserve), but the core bet on bitcoin has not changed.",
      ],
    },
    {
      id: "risks",
      title: "The biggest risks",
      bullets: [
        "Bitcoin price: holdings worth less than cost mean losses and weaker ability to raise money.",
        "Funding: preferred dividends and interest must be paid from the reserve, new issuance or bitcoin sales.",
        "Market structure: index exclusion or changes to how treasury companies are treated.",
        "Concentration: almost all value depends on one asset.",
      ],
    },
    {
      id: "bear-thesis",
      title: "The strongest case against the business",
      paras: [
        "The model needs a premium to work, and the premium needs bitcoin to rise; in a long downturn Strategy must sell bitcoin or issue at unattractive prices to meet about $1.3bn a year of payments. The counterpoint is its reserve of roughly three years of payments and long-dated debt, which reduce the risk of forced selling in the near term.",
      ],
    },
    {
      id: "scores",
      title: "Business scorecard",
      scores: [
        ["Business quality", 4, "Holding vehicle with a small software business"],
        ["Economic moat", 5, "Capital-markets access, dependent on a premium"],
        ["Management", 6, "Adaptive, single-minded"],
        ["Financial health", 5, "Reserve covers about three years; large fixed payments"],
        ["Growth potential", 5, "Tied to bitcoin and the premium"],
        ["Disruption resistance", 4, "ETFs offer bitcoin without the leverage"],
      ],
    },
  ],
  sources: [
    { label: "Strategy buys 1,500 BTC, holdings 855,000 (The Block, 21 December 2026)", href: "https://theblock.co/news/markets/2026-12-21-strategy-buys-1500-bitcoin-855000-btc-strive-bitmine-456324" },
    { label: "Strategy buys back $243M of STRC, holds 855,000 BTC and $4.8B of USD assets (Bitbo)", href: "https://bitbo.io/news/strategy-repurchases-243m-strc/" },
    { label: "Strategy company dashboard", href: "https://www.strategy.com/en" },
    { label: "Strategy Q3 2026 earnings summary (Quartr)", href: "https://quartr.com/events/strategy-inc-mstr-q3-2026_3Pb99vaz" },
    { label: "Strategy reports record Q3 operating income as CFO steps down (BitcoinTreasuries)", href: "https://bitcointreasuries.net/news/strategy-reports-record-dollar21-billion-q3-operating-income-as-cfo-steps-down" },
  ],
};
