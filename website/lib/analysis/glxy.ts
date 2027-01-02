// Galaxy Digital business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const GLXY: StockAnalysis = {
  ticker: "GLXY",
  name: "Galaxy Digital",
  asOf: "2 January 2027",
  summary:
    "Galaxy runs two businesses: a digital-assets franchise (trading, lending, asset management and staking) and an AI data-centre business built around its Helios campus in Texas, leased to CoreWeave. Q3 2026 net income was $323m and adjusted EBITDA $455m, helped by investment gains. The data-centre side adds contracted, steadier income; the digital-assets side still swings with crypto prices.",
  stats: [
    { label: "Net income, Q3 2026", value: "$323M", note: "9 months: $21M" },
    { label: "Adjusted EBITDA, Q3 2026", value: "$455M", note: "Data centres $69M" },
    { label: "Cash, stablecoins and Treasuries", value: "$4.9B", note: "30 September 2026" },
    { label: "Assets on platform", value: "$11B", note: "30 September 2026" },
  ],
  sections: [
    {
      id: "business",
      title: "Business model and revenue streams",
      paras: [
        "Digital Assets covers trading and lending for institutions, asset management and staking ($10.4bn combined, up 46% in Q3), and investment banking. Revenue looks huge ($8.1bn in Q3) because it includes the value of crypto it sells, matched by almost equal costs, so profit measures matter more.",
        "Data Centers: Helios has 1,630 MW of approved power and potential for 3,600 MW. The first 133 MW was delivered to CoreWeave, and data-centre adjusted EBITDA rose nearly fivefold in Q3 to $69m.",
      ],
    },
    {
      id: "moat",
      title: "Competitive advantages",
      paras: [
        "Galaxy is one of few listed firms with both an institutional crypto franchise and large AI power capacity. Its trading business gains from volatility and institutional adoption (for example, a staking partnership with BNY). Competitors include crypto-native firms and banks entering digital assets, and other data-centre developers.",
      ],
    },
    {
      id: "swot",
      title: "SWOT",
      swot: {
        strengths: ["Two growth engines", "Strong liquidity ($4.9B)", "Helios contracted with CoreWeave"],
        weaknesses: ["Earnings swing with crypto prices and investment marks", "Nine-month profit small"],
        opportunities: ["More Helios phases and tenants", "Tokenization and institutional staking"],
        threats: ["Crypto downturn", "CoreWeave concentration", "Construction risk"],
      },
    },
    {
      id: "management",
      title: "Management",
      paras: [
        "Founder Mike Novogratz leads the company; it completed its US listing and reorganisation in 2025 and has bought back 9.8 million shares in 2026, with a further $200m authorised.",
      ],
    },
    {
      id: "risks",
      title: "The biggest risks",
      bullets: ["Crypto prices and trading volumes.", "Valuation swings in its investments.", "Data-centre delivery and tenant concentration.", "Regulation of crypto trading and lending."],
    },
    {
      id: "bear-thesis",
      title: "The strongest case against the business",
      paras: [
        "Galaxy's profits come largely from gains on crypto and investments, which reverse in downturns; the first nine months of 2026 earned only $21m. The counterpoint is the data-centre business, whose leases add contracted income that does not depend on crypto.",
      ],
    },
    {
      id: "scores",
      title: "Business scorecard",
      scores: [
        ["Business quality", 6, "Cyclical with a steadier AI leg"],
        ["Economic moat", 6, "Institutional relationships and power"],
        ["Management", 7, "Founder-led, opportunistic"],
        ["Financial health", 8, "$4.9B liquidity"],
        ["Growth potential", 7, "Helios expansion"],
        ["Disruption resistance", 6, "Banks entering crypto"],
      ],
    },
  ],
  sources: [
    { label: "Galaxy announces third quarter 2026 results", href: "https://finviz.com/news/408549/galaxy-announces-third-quarter-2026-financial-results" },
    { label: "Galaxy Q3 2026 earnings summary (Quartr)", href: "https://quartr.com/events/galaxy-digital-inc-glxy-q3-2026_3PI5i9rf" },
    { label: "Galaxy Q3: data centre EBITDA up nearly fivefold (RootData)", href: "https://www.rootdata.com/news/803875" },
    { label: "Galaxy Q3 2026 results: repurchases and liquidity", href: "https://greenstocknews.com/news/tsx/glxy/galaxy-announces-third-quarter-2026-financial-results" },
  ],
};
