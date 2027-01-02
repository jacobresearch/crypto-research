// IREN business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const IREN: StockAnalysis = {
  ticker: "IREN",
  name: "IREN",
  asOf: "2 January 2027",
  summary:
    "A former bitcoin miner that now rents NVIDIA GPUs to AI companies from data centres it owns, with Microsoft, NVIDIA and a frontier AI lab among its customers. AI Cloud revenue nearly tripled to $200m in the September 2026 quarter at an 86% segment gross margin, and it has a $20.3bn revenue backlog. The business is now a capital-heavy AI cloud funded largely by debt, with its main risks in delivery timing, financing and customer concentration.",
  stats: [
    { label: "AI Cloud revenue, Q1 FY27", value: "$200M", note: "+182% on the prior quarter" },
    { label: "Revenue backlog", value: "$20.3B", note: "About two-thirds investment grade" },
    { label: "Operating ARR", value: "$1B", note: "Target over $4B by Jan–Feb 2027" },
    { label: "Net loss, Q1 FY27", value: "$263M", note: "Adjusted EBITDA $66M" },
  ],
  sections: [
    {
      id: "business",
      title: "Business model and revenue streams",
      paras: [
        "IREN owns land, power connections and data centres in Texas and British Columbia. It buys NVIDIA systems and rents them as AI cloud capacity, or leases whole halls, as it did for Microsoft at Horizon 1. In the quarter to 30 September 2026, AI Cloud revenue was $200m ($135m cloud services, $65m lease), and bitcoin mining fell to $28m as the company wound it down.",
      ],
      table: {
        caption: "Quarterly results (US$ millions)",
        head: ["Line", "Sep 2026 quarter", "Jun 2026 quarter"],
        rows: [["AI Cloud revenue", "200", "71"], ["Bitcoin mining revenue", "28", "67"], ["Total revenue", "228", "137"], ["Net income (loss)", "(263)", "(684)"], ["Adjusted EBITDA", "66", "19"]],
        note: "IREN Q1 FY27 results, 5 November 2026.",
      },
    },
    {
      id: "moat",
      title: "Competitive advantages",
      paras: [
        "Its edge is owning the scarce inputs: grid connections, land and buildings, which let it deliver capacity faster than many rivals and fund growth against the assets. NVIDIA Exemplar Cloud status for its GB300 systems helps it win demanding customers. The weakness is that GPU rental is competitive, prices for older chips fall, and hyperscalers can build their own capacity.",
      ],
    },
    {
      id: "swot",
      title: "SWOT",
      swot: {
        strengths: ["Owns power, land and buildings", "86% AI Cloud segment gross margin", "$20.3B backlog with strong counterparties"],
        weaknesses: ["Still loss-making at the net level", "Heavy capex funded by debt", "Revenue concentrated in a few customers"],
        opportunities: ["Expansion at Sweetwater and other sites", "More frontier-lab contracts"],
        threats: ["Delivery delays (the $4B ARR target slipped)", "GPU rental prices falling", "Tighter financing for AI infrastructure"],
      },
    },
    {
      id: "balance-sheet",
      title: "Balance sheet and funding",
      paras: [
        "IREN plans about $15bn of further capex in fiscal 2027, funded by customer prepayments, debt and equity; it carried about $3.7bn of convertible notes earlier in 2026. Funding has tightened: it cut planned capex for financing reasons and moved its $4bn ARR target into January, possibly February, 2027 after Microsoft asked for network changes.",
      ],
    },
    {
      id: "risks",
      title: "The biggest risks",
      bullets: [
        "Execution: delays in bringing capacity online push revenue out.",
        "Financing: the build-out depends on debt and equity markets staying open.",
        "Customers: a few large contracts make up most of the backlog.",
        "Technology: GPUs lose value quickly as new generations arrive.",
      ],
    },
    {
      id: "bear-thesis",
      title: "The strongest case against the business",
      paras: [
        "IREN has swapped bitcoin price risk for AI credit risk: it borrows heavily to buy chips that depreciate fast and rents them to a handful of customers. If AI demand or neocloud pricing weakens before contracts are fully delivered, the debt remains. The counterpoint is its long contracts with investment-grade counterparties and ownership of the underlying power and sites.",
      ],
    },
    {
      id: "scores",
      title: "Business scorecard",
      scores: [
        ["Business quality", 6, "High margins, capital heavy"],
        ["Economic moat", 6, "Power and sites"],
        ["Management", 7, "Fast pivot, some slippage"],
        ["Financial health", 5, "Large debt-funded capex"],
        ["Growth potential", 8, "$20.3B backlog"],
        ["Disruption resistance", 5, "Competitive GPU rental market"],
      ],
    },
  ],
  sources: [
    { label: "IREN Reports Q1 FY27 Results (SEC 8-K, 5 November 2026)", href: "https://www.sec.gov/Archives/edgar/data/0001878848/000187884826000065/irenreportsq1-fy27result.htm" },
    { label: "IREN Q1 FY27 results press release (StreetInsider)", href: "https://www.streetinsider.com/Press+Releases/IREN+Reports+Q1+FY27+Results/27299448.html" },
    { label: "IREN's AI cloud revenue nearly triples, ARR target slips (Earnings Whispers)", href: "https://finviz.com/news/418178/irens-ai-cloud-revenue-nearly-triples-but-a-wider-than-expected-loss-a-slipped-arr-target-and-a-financing-driven-capex-cut-set-the-tone" },
    { label: "Bitcoin miners face breakeven pressure as AI pivot accelerates (The Block, CoinShares)", href: "https://www.theblock.co/post/395259" },
  ],
};
