// Which pages each sector has, shared by the sidebar, the sector tabs and the
// routes. Pure data, so client components can import it.
import { chartId } from "../share";
import { landscapeFor } from "../landscapes";

export type SectorView = { id: string; name: string; description?: string };

/** AI dashboards are split into subsector pages. */
export const AI_VIEWS: SectorView[] = [
  { id: "models", name: "Models & Intelligence", description: "Training compute, algorithmic efficiency, training data and reasoning." },
  { id: "semiconductors", name: "Semiconductors", description: "AI chip performance and shipments, NVIDIA's customers and NVIDIA against AMD." },
  { id: "data-centres", name: "Data Centres", description: "Frontier data centre capacity and US construction spending." },
  { id: "energy", name: "Energy", description: "The power drawn by the AI chips shipped so far." },
  { id: "financials", name: "Corporate Financials", description: "Hyperscaler capex, margins and free cash flow, where the spending goes, and chipmakers' guidance." },
  { id: "credit", name: "Credit", description: "The bonds that pay for AI data centres: what they cost, who pays the rent and when they fall due." },
  { id: "adoption", name: "Adoption", description: "Enterprise AI use across Europe, by company size and country." },
  { id: "agentic-economy", name: "Agentic Economy", description: "Automation, MCP servers, on-chain agents and paid API calls." },
  { id: "decentralised-compute", name: "Decentralised Compute", description: "Decentralised GPU markets against the clouds: capacity, leases, spending and price per GPU-hour." },
];

/** The page listing a sector's dashboards, for sectors split into several. */
export const DIRECTORY_VIEW: SectorView = { id: "dashboards", name: "All dashboards" };

const SINGLE: SectorView[] = [{ id: "charts", name: "Dashboards" }];

/** Sectors with dashboards; the rest have an overview, companies and media only. */
const DASHBOARD_VIEWS: Record<string, SectorView[]> = {
  ai: AI_VIEWS,
  "quantum-computing": [
    { id: "hardware", name: "Hardware race", description: "Explore processor releases by architecture, gate quality and the targets companies have set." },
    { id: "commercialisation", name: "Commercialisation", description: "Compare quarterly revenue, new orders and contracted work across four listed companies." },
  ],
  macro: SINGLE,
  robotics: SINGLE,
  crypto: SINGLE,
  stablecoins: SINGLE,
  tokenization: SINGLE,
  fintech: SINGLE,
  payments: SINGLE,
  cybersecurity: SINGLE,
  biotech: SINGLE,
  "space-economy": [
    { id: "launch", name: "Launch & spacecraft", description: "How much launch capacity goes to outside customers, and what is on order at Rocket Lab?" },
    { id: "connectivity", name: "Connectivity", description: "Starlink subscriptions, revenue mix and Iridium’s connected devices." },
    { id: "earth-observation", name: "Earth observation", description: "How much of Planet’s imagery business is recurring, and when could contracted work become revenue?" },
  ],
  energy: [
    { id: "charts", name: "Power infrastructure", description: "Turbine orders, grid equipment demand and battery deployment at GE Vernova and Tesla." },
    { id: "nuclear", name: "Nuclear & uranium", description: "Constellation’s nuclear output and outage days alongside Cameco’s uranium production and sales." },
    { id: "data-centres", name: "Data centre demand", description: "Metered electricity use in Ireland, global projections and nuclear power agreements with technology companies." },
  ],
};

/** The sections of single-page sectors' dashboards, shown as a row of links under Dashboards. */
export const SECTOR_SECTIONS: Record<string, SectorView[]> = {
  macro: [
    { id: "aging-population", name: "Aging Population" },
    { id: "deglobalisation", name: "Deglobalisation & the Dollar" },
    { id: "yields", name: "Yields" },
  ],
  biotech: [
    { id: "ai-drug-pipeline", name: "AI Drug Pipeline" },
    { id: "cost-of-new-drugs", name: "Cost of New Drugs" },
    { id: "research-funding", name: "Research Funding" },
    { id: "patent-cliff", name: "Patent Cliff & Buying Power" },
    { id: "desci", name: "DeSci" },
  ],
  robotics: [
    { id: "adoption", name: "Adoption" },
    { id: "reliability", name: "Reliability" },
    { id: "economics", name: "Economics" },
    { id: "funding", name: "Funding and Exits" },
    { id: "production", name: "Production" },
    { id: "demand", name: "Demand" },
    { id: "companies", name: "Companies" },
    { id: "physical-ai-depin", name: "DePIN for Physical AI" },
    { id: "decentralised-robotics", name: "Decentralised Robotics" },
  ],
  crypto: [
    { id: "market", name: "Market" },
    { id: "bitcoin-network", name: "Bitcoin Network" },
    { id: "protocol-revenue", name: "Protocol Revenue" },
    { id: "depin", name: "DePIN" },
    { id: "trading", name: "Spot Trading" },
    { id: "derivatives", name: "Derivatives" },
    { id: "institutions", name: "Company Holders" },
    { id: "ai-inference", name: "AI Inference" },
  ],
  stablecoins: [
    { id: "supply", name: "Supply" },
    { id: "issuers", name: "Issuers & Backing" },
    { id: "chains", name: "Chains" },
  ],
  tokenization: [
    { id: "market-size", name: "Market Size" },
    { id: "assets", name: "Assets & Issuers" },
  ],
  payments: [
    { id: "volume", name: "Volume" },
    { id: "take-rates", name: "Take Rates" },
  ],
  cybersecurity: [{ id: "banks", name: "Banks" }],
  fintech: [
    { id: "financial-super-app-tracker", name: "Super apps" },
    { id: "customer-flows", name: "Customer flows & revenue mix" },
    { id: "revenue-growth", name: "Revenue growth" },
    { id: "trading", name: "Trading activity" },
  ],
};

export const COMPANIES_VIEW: SectorView = { id: "companies", name: "Companies" };
export const MEDIA_VIEW: SectorView = { id: "media", name: "Research & Media" };
export const LANDSCAPE_VIEW: SectorView = {
  id: "landscape",
  name: "Landscape",
  description: "Who is building the sector: the main companies, grouped by what they do.",
};
export const hasLandscape = (slug: string): boolean => Boolean(landscapeFor(slug));

export const CALENDAR_VIEW: SectorView = {
  id: "calendar",
  name: "Calendar",
  description: "Confirmed dates that can move the sector, each linked to the official source.",
};

/** Flagship pages a sector has of its own, shown as tabs straight after Overview. */
export const FEATURE_VIEWS: Record<string, SectorView[]> = {
  tokenization: [
    {
      id: "tokenized-equities",
      name: "Tokenized Equities",
      description:
        "Fifty companies building tokenized stocks: value-chain role, what each token gives the holder, licences, deals, adoption and a SWOT.",
    },
  ],
};
export const BANK_CHARTERS_VIEW: SectorView = {
  id: "bank-charters",
  name: "Bank Charters",
  description:
    "Which crypto and fintech firms have applied for a US national bank charter, and where each stands with the OCC, linked to the decision letters.",
};
// The bank charter tracker (components/charters/Tracker.tsx) is a feature tab of three sectors.
for (const slug of ["stablecoins", "fintech", "payments"]) FEATURE_VIEWS[slug] = [...(FEATURE_VIEWS[slug] ?? []), BANK_CHARTERS_VIEW];
export const featureViews = (slug: string): SectorView[] => FEATURE_VIEWS[slug] ?? [];
export const TOKENIZED_EQUITIES_HREF = "/dashboards/tokenization/tokenized-equities";

export const dashboardViews = (slug: string): SectorView[] => DASHBOARD_VIEWS[slug] ?? [];

/** Every page under a sector after its overview, in tab order. */
export const sectorViews = (slug: string): SectorView[] => [
  ...featureViews(slug),
  ...(hasLandscape(slug) ? [LANDSCAPE_VIEW] : []),
  CALENDAR_VIEW,
  ...(dashboardViews(slug).length > 1 ? [DIRECTORY_VIEW] : []),
  ...dashboardViews(slug),
  COMPANIES_VIEW,
  MEDIA_VIEW,
];

/** Where the Dashboards tab goes: the directory when there are several pages. */
export const dashboardsHref = (slug: string): string | null => {
  const views = dashboardViews(slug);
  if (views.length === 0) return null;
  return `/dashboards/${slug}/${views.length > 1 ? DIRECTORY_VIEW.id : views[0].id}`;
};

export const QUANTUM_CHARTS = {
  hardware: ["Quantum hardware milestones", "Rigetti’s 108-qubit system", "Roadmap targets"],
  commercialisation: ["D-Wave cloud adoption", "Quarterly revenue", "D-Wave bookings and revenue", "Contracted work"],
};

// Which AI page each chart is on, by card title.
export const AI_CHARTS: Record<string, string[]> = {
  models: [
    "Training larger and more capable models",
    "Improving algorithms and data quality",
    "Training on more data per parameter",
    "Allocating additional compute to reasoning",
  ],
  semiconductors: [
    "Developing better semiconductor architectures",
    "AI accelerator shipments",
    "Who buys NVIDIA's data centre chips",
    "NVIDIA and AMD in data centres",
  ],
  "data-centres": ["Increasing data-centre capacity", "US data centre construction spending"],
  energy: ["Energy needed for AI"],
  financials: [
    "Capex as a share of revenue",
    "Margins across the AI value chain",
    "How capex guidance moved",
    "Capex guidance against what was spent",
    "Hyperscaler free cash flow",
    "AWS and Google Cloud revenue",
    "Where the AI capex goes",
    "Guidance against results",
  ],
  "decentralised-compute": ["GPUs offered and leased on Akash", "What customers pay Akash", "What a GPU-hour costs"],
  credit: ["What it cost to borrow against a data centre", "Who pays the rent sets the price", "When the money falls due"],
  adoption: ["Enterprise AI adoption in Europe", "AI adoption by country"],
  "agentic-economy": [
    "How much of the work Claude does on its own",
    "MCP servers in the official registry",
    "AI agents registered on-chain",
    "Paid APIs for agents: x402 calls",
  ],
};

// Section anchors from before the split, to the page that now holds them.
const AI_SECTIONS: Record<string, string> = {
  "model-training": "models",
  "algorithms-data": "models",
  reasoning: "models",
  semiconductors: "semiconductors",
  "data-centres": "data-centres",
  energy: "energy",
  adoption: "adoption",
  "agentic-economy": "agentic-economy",
  "hyperscaler-capex": "financials",
};

export const SPACE_CHARTS = {
  launch: ["Rocket Lab order book", "Who uses Falcon?", "SpaceX launch activity"],
  connectivity: ["Starlink subscriptions", "SpaceX connectivity revenue", "Iridium connected devices"],
  "earth-observation": ["Planet contracted work", "Recurring contract value", "When could Planet recognise revenue?"],
};

export const ENERGY_CHARTS = {
  charts: ["Turbine orders and sales", "Grid equipment demand", "Battery storage deployments", "Megapack factory capacity"],
  nuclear: ["Nuclear generation and utilisation", "Nuclear outage days", "Uranium production and sales"],
  "data-centres": ["Metered data centre demand", "Ireland’s electricity mix by customer", "Nuclear power agreements", "Global data centre outlook"],
};

const directories: Record<string, Record<string, string[]>> = {
  ai: AI_CHARTS,
  energy: ENERGY_CHARTS,
  "space-economy": SPACE_CHARTS,
  "quantum-computing": QUANTUM_CHARTS,
};

export const chartTitles = (slug: string, view: string) => directories[slug]?.[view] ?? [];

function viewForChart(slug: string, id: string) {
  return Object.entries(directories[slug] ?? {}).find(([, titles]) =>
    titles.some(title => chartId(title) === id)
  )?.[0];
}

/** Link directly to a chart, including its subpage in a multi-page sector. */
export function chartHref(slug: string, title: string): string {
  const id = chartId(title);
  const view = viewForChart(slug, id) ?? (slug === "ai" ? "financials" : "charts");
  return `/dashboards/${slug}/${view}#${id}`;
}

/** The page a section anchor is on. */
export function sectionHref(slug: string, section: string): string {
  if (slug === "ai") return `/dashboards/ai/${AI_SECTIONS[section] ?? "models"}`;
  return `/dashboards/${slug}/charts#${section}`;
}

/** Where an old /dashboards/<slug>#anchor link now points, or null if the sector has no dashboards. */
export function legacyHref(slug: string, anchor: string): string | null {
  if (dashboardViews(slug).length === 0) return null;
  if (directories[slug]) {
    const view = viewForChart(slug, anchor);
    if (view) return `/dashboards/${slug}/${view}#${anchor}`;
    if (slug === "energy" && ["generation", "grid", "storage", "sources"].includes(anchor)) return sectionHref(slug, anchor);
    if (slug === "ai" && AI_SECTIONS[anchor]) return `/dashboards/ai/${AI_SECTIONS[anchor]}`;
    return null;
  }
  return `/dashboards/${slug}/charts#${anchor}`;
}
