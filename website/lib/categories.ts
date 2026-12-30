export type Category = {
  slug: string;
  name: string;
  summary: string;
  /** True once the category has its own page with live data. */
  live: boolean;
  /** Overview label for a live category, if not "Live data". */
  liveLabel?: string;
};

// Single source for the Market Intelligence sidebar, overview and category pages.
// To give a category its own dashboard, add app/dashboards/<slug>/page.tsx and set live.
export const categories: Category[] = [
  {
    slug: "macro",
    name: "Macro",
    summary: "Rates, the yield curve and what is driving moves in real yields.",
    live: true,
  },
  {
    slug: "ai",
    name: "AI",
    summary: "Hyperscaler capital expenditure and revenue growth across the AI value chain.",
    live: true,
  },
  {
    slug: "robotics",
    name: "Robotics",
    summary: "Industrial automation, humanoids, autonomous vehicles and the components behind them.",
    live: false,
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
