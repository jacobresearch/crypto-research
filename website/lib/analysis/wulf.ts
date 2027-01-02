// TeraWulf business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const WULF: StockAnalysis = {
  ticker: "WULF",
  name: "TeraWulf",
  asOf: "2 January 2027",
  summary:
    "A former bitcoin miner turning into an AI data-centre developer. HPC leases, mainly to Fluidstack backed by Google guarantees, were 83% of Q3 2026 revenue of $76m, and it signed a roughly 401 MW, 20-year lease with Anthropic worth about $19bn. It is still early: adjusted EBITDA was negative in Q3, and most contracted capacity is yet to be built, funded with large debt.",
  stats: [
    { label: "Revenue, Q3 2026", value: "$76.2M", note: "+51% year on year" },
    { label: "HPC lease revenue", value: "$63.0M", note: "83% of revenue" },
    { label: "Anthropic lease", value: "~$19B", note: "About 401 MW, 20 years" },
    { label: "Adjusted EBITDA, Q3", value: "−$12.8M", note: "Net income $710M was non-cash" },
  ],
  sections: [
    {
      id: "business",
      title: "Business model and revenue streams",
      paras: [
        "TeraWulf develops data-centre campuses (Lake Mariner in New York, Abernathy in Texas, and sites in Kentucky) and leases them to AI tenants. In Q3 2026 HPC lease revenue was $63.0m, of which rent was $46.0m (up 71% on Q2), with the rest power pass-through and fit-out. Bitcoin mining revenue fell 69% to $13.2m.",
        "Q3 net income of $710m came mostly from non-cash fair-value changes on warrants; operating loss was $88.2m.",
      ],
    },
    {
      id: "moat",
      title: "Competitive advantages",
      paras: [
        "Its advantages are contracted power (its Kentucky capacity rose from 500 MW to 1 GW, pending approval) and credit support from Google on Fluidstack leases and Anthropic project financing. That makes its leases bankable. Its weakness is scale and execution: most value depends on buildings not yet delivered.",
      ],
    },
    {
      id: "swot",
      title: "SWOT",
      swot: {
        strengths: ["Google-backed leases", "Large Anthropic contract", "Growing contracted power"],
        weaknesses: ["Negative adjusted EBITDA", "Heavy debt", "Small revenue today"],
        opportunities: ["250–500 MW more contracted capacity targeted", "Kentucky expansion"],
        threats: ["Construction delays (first Anthropic phases late 2027)", "Financing costs", "Tenant concentration"],
      },
    },
    {
      id: "balance-sheet",
      title: "Balance sheet and funding",
      paras: [
        "TeraWulf carried about $5.7bn to $5.8bn of debt earlier in 2026 to fund its campuses, and arranged project financing with a Google credit backstop for the Anthropic lease. An engineering and construction contract with Fluor covers three buildings.",
      ],
    },
    {
      id: "risks",
      title: "The biggest risks",
      bullets: ["Delivery on schedule.", "Debt service before rent ramps.", "Dependence on a few tenants and on Google's support.", "Dilution from warrants and equity raises."],
    },
    {
      id: "bear-thesis",
      title: "The strongest case against the business",
      paras: [
        "TeraWulf's value rests on future buildings funded with debt, and its current operations lose money. Any delay pushes rent out while interest keeps running. The counterpoint is the quality of its counterparties and credit support, which few peers have.",
      ],
    },
    {
      id: "scores",
      title: "Business scorecard",
      scores: [
        ["Business quality", 6, "Early, contracted"],
        ["Economic moat", 6, "Power and credit support"],
        ["Management", 7, "Strong deal-making"],
        ["Financial health", 4, "Large debt, negative EBITDA"],
        ["Growth potential", 8, "Anthropic and Fluidstack contracts"],
        ["Disruption resistance", 6, "Competition for tenants"],
      ],
    },
  ],
  sources: [
    { label: "TeraWulf books $63M of Q3 HPC lease revenue (Blockspace, 6 November 2026)", href: "https://blockspace.media/insight/terawulf-third-quarter-earnings-2026/" },
    { label: "TeraWulf's mining revenue falls 69% as HPC leasing surges (The Block)", href: "https://theblock.co/news/business/2026-11-06-terawulfs-bitcoin-mining-revenue-falls-69-as-hpc-leasing-surges-amid-anthropic-buildout-435885" },
    { label: "TeraWulf Q3 2026 results: Anthropic lease (StockHub)", href: "https://stockhub.kr/en/insights/view_1793974308902_ckntnn1qv" },
    { label: "The great pivot: bitcoin miners shift toward AI (MarketScreener)", href: "https://uk.marketscreener.com/news/the-great-pivot-bitcoin-miners-shift-towards-artificial-intelligence-ce7f5ddadd8ff020" },
  ],
};
