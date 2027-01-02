// Core Scientific business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const CORZ: StockAnalysis = {
  ticker: "CORZ",
  name: "Core Scientific",
  asOf: "2 January 2027",
  summary:
    "A former bitcoin miner, now a landlord for AI hardware: it provides power, cooling and space to CoreWeave and AMD under long leases. Colocation was 92% of Q3 2026 revenue of $233m, and about 1.12 GW is contracted for more than $24bn of revenue. Its strengths are long contracts and predictable rent; its weakness is dependence on CoreWeave, which was about 84% of revenue in the first nine months.",
  stats: [
    { label: "Revenue, Q3 2026", value: "$232.9M", note: "vs $81.1M a year earlier" },
    { label: "Colocation share of revenue", value: "92%", note: "Q3 2026" },
    { label: "Contracted revenue", value: "$24B+", note: "About 1.12 GW" },
    { label: "Adjusted EBITDA margin", value: "57%", note: "Q3 2026" },
  ],
  sections: [
    {
      id: "business",
      title: "Business model and revenue streams",
      paras: [
        "Core Scientific builds and operates high-density data centres and licenses capacity to tenants, who bring their own GPUs. In Q3 2026 colocation revenue was $215.4m, of which $157.3m was licence fees and $57.6m power passed through at cost. It was billing for 485 MW, which the company says represents over $700m of annualised colocation revenue. Bitcoin mining is being wound down, with hosted mining due to end by year-end 2026.",
      ],
      table: {
        caption: "Colocation revenue and share of total (US$ millions)",
        head: ["Quarter", "Colocation", "Total", "Share"],
        rows: [["Q3 2025", "15.0", "81.1", "18%"], ["Q1 2026", "77.5", "115.2", "67%"], ["Q2 2026", "136.7", "164.2", "83%"], ["Q3 2026", "215.4", "232.9", "92%"]],
        note: "Company results as compiled by Stocktwits.",
      },
    },
    {
      id: "moat",
      title: "Competitive advantages",
      paras: [
        "It has large sites with power already connected, experience running dense loads, and long leases (CoreWeave's expanded deal alone is worth about $10.2bn over 12 years). Colocation gross margin was 60% in Q3. Rival developers, including other former miners, are chasing the same tenants, but contracted leases give Core Scientific years of visible revenue.",
      ],
    },
    {
      id: "swot",
      title: "SWOT",
      swot: {
        strengths: ["Long contracted leases", "57% adjusted EBITDA margin", "Large powered sites"],
        weaknesses: ["CoreWeave about 84% of revenue", "Heavy capex ($985M in Q3)"],
        opportunities: ["Second colocation agreement across five campuses", "New tenants such as AMD"],
        threats: ["CoreWeave's own financial health", "Construction delays", "Power constraints"],
      },
    },
    {
      id: "balance-sheet",
      title: "Balance sheet and funding",
      paras: [
        "Capex reached $985m in Q3. CoreWeave revenue flows into a lockbox that secures $3.3bn of 7.75% senior secured notes due 2031. Cash receipts trail reported revenue in early lease years because rent is straight-lined. Q3 net income of $1.18bn was mainly a non-cash gain on warrants, not operations.",
      ],
    },
    {
      id: "risks",
      title: "The biggest risks",
      bullets: ["Tenant concentration in CoreWeave.", "Execution on new campuses.", "Leverage tied to one customer's payments.", "Grid curtailment during emergencies."],
    },
    {
      id: "bear-thesis",
      title: "The strongest case against the business",
      paras: [
        "Core Scientific is effectively a leveraged bet on CoreWeave: if its main tenant struggles, the rent that services its debt is at risk. The counterpoint is that the leases are long, the sites are valuable to other AI tenants, and AMD's contract has started to diversify revenue.",
      ],
    },
    {
      id: "scores",
      title: "Business scorecard",
      scores: [
        ["Business quality", 7, "Contracted rent"],
        ["Economic moat", 6, "Powered sites"],
        ["Management", 7, "Delivered the pivot"],
        ["Financial health", 6, "Secured debt tied to one tenant"],
        ["Growth potential", 7, "1.12 GW contracted"],
        ["Disruption resistance", 6, "Competition for tenants"],
      ],
    },
  ],
  sources: [
    { label: "Core Scientific Q3 2026 results (8-K, 5 November 2026)", href: "https://last10k.com/sec-filings/corz/0001839341-26-000028.htm" },
    { label: "Core Scientific Q3 2026 earnings summary (Quartr)", href: "https://quartr.com/events/core-scientific-inc-corz-q3-2026_oqh0bodn" },
    { label: "Colocation revenue rises 58% as billing reaches 485 MW (Blockspace)", href: "https://blockspace.media/insight/core-scientific-colocation-revenue-rises/" },
    { label: "Core Scientific's AI business is 92% of revenue (Stocktwits)", href: "https://stocktwits.com/news-articles/markets/equity/core-scientific-s-ai-business-now-accounts-for-92-of-its-total-revenue-ceo-says-first-colocation-deal-nearing-full-delivery/cNG1mpBR945" },
    { label: "Bitcoin miners are becoming AI companies (CoinDesk)", href: "https://www.coindesk.com/markets/2026/03/27/bitcoin-miners-are-becoming-ai-companies-and-selling-their-btc-to-fund-the-transition" },
  ],
};
