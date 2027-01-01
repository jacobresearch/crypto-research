// Companies with a profile page, built from their investor presentations
// (company_deck_metrics). Pure data, so any page can link to them.

export type ProfileConfig = {
  ticker: string;
  name: string;
  irUrl: string;
  /** Segment revenue lines, metric key to label, in legend order. */
  segments: { metric: string; label: string; color: string }[];
  /** Sectors it appears in, for links back. */
  sectors: { slug: string; name: string }[];
};

export const PROFILES: ProfileConfig[] = [
  {
    ticker: "NVDA",
    name: "NVIDIA",
    irUrl: "https://investor.nvidia.com/financial-info/quarterly-results/default.aspx",
    segments: [
      { metric: "data_center", label: "Data Center", color: "var(--chart-1)" },
      { metric: "gaming_revenue", label: "Gaming", color: "var(--chart-2)" },
    ],
    sectors: [
      { slug: "ai", name: "AI" },
      { slug: "robotics", name: "Robotics" },
    ],
  },
  {
    ticker: "AMD",
    name: "AMD",
    irUrl: "https://ir.amd.com/financial-information/quarterly-results",
    segments: [
      { metric: "data_center", label: "Data Center", color: "var(--chart-8)" },
      { metric: "client_revenue", label: "Client", color: "var(--chart-2)" },
      { metric: "gaming_revenue", label: "Gaming", color: "var(--chart-4)" },
      { metric: "client_gaming_revenue", label: "Client and Gaming", color: "var(--chart-5)" },
      { metric: "embedded_revenue", label: "Embedded", color: "var(--chart-3)" },
    ],
    sectors: [{ slug: "ai", name: "AI" }],
  },
];

export const profileFor = (ticker: string) => PROFILES.find((p) => p.ticker.toLowerCase() === ticker.toLowerCase());

/** The profile page for a company name or ticker in a directory, if it has one. */
export function profileHref(name: string, ticker?: string): string | undefined {
  const p = PROFILES.find((x) => x.name === name || (ticker && x.ticker === ticker));
  return p ? `/companies/${p.ticker.toLowerCase()}` : undefined;
}
