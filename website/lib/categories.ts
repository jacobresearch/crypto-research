export type Category = {
  slug: string;
  name: string;
  summary: string;
  /** True once the category has its own page with live data. */
  live: boolean;
  /** Overview label for a live category, if not "Live data". */
  liveLabel?: string;
  /** Groups of charts on the page, listed under the category in the sidebar. */
  sections?: { id: string; name: string }[];
};

// Single source for the Market Intelligence sidebar, overview and category pages.
// Sector pages: lib/sectors (content, views) and app/dashboards/[category]. Dashboards live in app/dashboards/_sectors.
export const categories: Category[] = [
  {
    slug: "macro",
    name: "Macro",
    summary: "Aging populations, deglobalisation and the dollar, and what is driving US Treasury yields.",
    live: true,
    sections: [
      { id: "aging-population", name: "Aging Population" },
      { id: "deglobalisation", name: "Deglobalisation & Dollar" },
      { id: "yields", name: "Yields" },
    ],
  },
  {
    slug: "ai",
    name: "AI",
    summary: "The race to train larger models, the chips, data centres and power it runs on, and the hyperscaler spending behind it.",
    live: true,
    sections: [
      { id: "model-training", name: "Model Training" },
      { id: "algorithms-data", name: "Algorithms & Data" },
      { id: "reasoning", name: "Reasoning" },
      { id: "semiconductors", name: "Semiconductors" },
      { id: "data-centres", name: "Data Centres" },
      { id: "energy", name: "Energy" },
      { id: "adoption", name: "Adoption" },
      { id: "agentic-economy", name: "Agentic Economy" },
      { id: "hyperscaler-capex", name: "Hyperscaler Capex" },
    ],
  },
  {
    slug: "robotics",
    name: "Robotics",
    summary: "Industrial automation, humanoids, autonomous vehicles and the components behind them.",
    live: true,
    sections: [
      { id: "production", name: "Production" },
      { id: "demand", name: "Demand" },
      { id: "companies", name: "Companies" },
    ],
  },
  {
    slug: "crypto",
    name: "Crypto",
    summary: "Market size, where crypto trades, leverage and the companies holding it.",
    live: true,
    sections: [
      { id: "market", name: "Market" },
      { id: "trading", name: "Spot Trading" },
      { id: "derivatives", name: "Derivatives" },
      { id: "institutions", name: "Company Holders" },
      { id: "ai-inference", name: "AI Inference" },
    ],
  },
  {
    slug: "stablecoins",
    name: "Stablecoins",
    summary: "Stablecoin supply, issuers, backing and the chains they run on.",
    live: true,
    sections: [
      { id: "supply", name: "Supply" },
      { id: "issuers", name: "Issuers & Backing" },
      { id: "chains", name: "Chains" },
    ],
  },
  {
    slug: "tokenization",
    name: "Tokenization",
    summary: "Tokenized funds, treasuries and other real-world assets moving on-chain.",
    live: true,
    sections: [
      { id: "market-size", name: "Market Size" },
      { id: "assets", name: "Assets & Issuers" },
    ],
  },
  {
    slug: "fintech",
    name: "Fintech",
    summary: "Brokerages, trading apps and the convergence of financial apps.",
    live: true,
    liveLabel: "Monthly data",
  },
  {
    slug: "payments",
    name: "Payments",
    summary: "Payment volume and take rates across wallets, merchant acquiring, lending at checkout and cross-border payments.",
    live: true,
    liveLabel: "Quarterly data",
    sections: [
      { id: "volume", name: "Volume" },
      { id: "take-rates", name: "Take Rates" },
    ],
  },
  {
    slug: "quantum-computing",
    name: "Quantum Computing",
    summary: "Hardware, software and the path to commercial use.",
    live: true,
    liveLabel: "Quarterly data",
  },
  {
    slug: "cybersecurity",
    name: "Cybersecurity",
    summary: "Threats, breaches and the spending and companies that defend against them.",
    live: true,
    sections: [{ id: "banks", name: "Banks" }],
  },
  {
    slug: "space-economy",
    name: "Space Economy",
    summary: "Launch capacity, satellite connectivity and the market for Earth observation data.",
    live: true,
    liveLabel: "Quarterly data",
  },
  {
    slug: "biotech",
    name: "Biotech",
    summary: "Drug development, approvals and the funding behind new therapies.",
    // Dashboards built 1 January 2027; listed once approved (the page itself is reachable).
    live: false,
  },
  {
    slug: "energy",
    name: "Energy",
    summary: "Power infrastructure, nuclear generation, uranium supply and electricity demand from data centres.",
    live: true,
    liveLabel: "Quarterly data",
  },
];
