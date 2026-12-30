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
// To give a category its own dashboard, add app/dashboards/<slug>/page.tsx and set live.
export const categories: Category[] = [
  {
    slug: "macro",
    name: "Macro",
    summary: "Aging populations and what they cost, and what is driving US Treasury yields.",
    live: true,
    sections: [
      { id: "aging-population", name: "Aging Population" },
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
    summary: "Exchange volumes, stablecoins and institutional flows across digital assets.",
    live: false,
  },
  {
    slug: "tokenization",
    name: "Tokenization",
    summary: "Tokenized funds, treasuries and other real-world assets moving on-chain.",
    live: false,
  },
  {
    slug: "fintech",
    name: "Fintech",
    summary: "Payments, brokerages and the convergence of financial apps.",
    live: true,
    liveLabel: "Monthly data",
  },
  {
    slug: "quantum-computing",
    name: "Quantum Computing",
    summary: "Hardware, software and the path to commercial use.",
    live: false,
  },
];
