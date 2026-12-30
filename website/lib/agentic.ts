/** The agentic economy signals, as the market-terminal imports store them. */

export type EconomicIndexMonth = {
  automation?: number;
  augmentation?: number;
  directive?: number;
  feedback_loop?: number;
  task_iteration?: number;
  learning?: number;
  validation?: number;
  none?: number;
  /** Mean AI autonomy, 1 to 5. */
  ai_autonomy?: number;
  work?: number;
};

export type EconomicIndexData = {
  as_of: string;
  release: string;
  version: string;
  data_through: string;
  /** Product to month (YYYY-MM) to metrics. */
  sources: Record<string, Record<string, EconomicIndexMonth>>;
  /** Product to month to what changed in Anthropic's sampling. */
  known_breaks: Record<string, Record<string, string>>;
  carried_forward: string[];
  source: string;
};

export const PRODUCTS: { key: string; name: string; color: string }[] = [
  { key: "1p_api", name: "API", color: "var(--chart-1)" },
  { key: "claude_code", name: "Claude Code", color: "var(--chart-2)" },
  { key: "claude_ai", name: "Chat and Cowork", color: "var(--chart-3)" },
];

export type Erc8004Chain = {
  chain_id: number;
  name: string;
  agents: number;
  new_agents: number;
  feedbacks: number;
  mcp_agents: number;
  a2a_agents: number;
};

export type Erc8004Data = {
  as_of: string;
  agents: number;
  new_agents: number;
  feedbacks: number;
  mcp_agents: number;
  a2a_agents: number;
  testnet_agents: number;
  networks: number;
  chains: Erc8004Chain[];
  source: string;
};

export type McpRegistryData = {
  as_of: string;
  servers: number;
  remote: number;
  package: number;
  both: number;
  new_30d: number;
  /** Month (YYYY-MM) to servers first published that month. */
  new_by_month: Record<string, { all: number; remote: number }>;
  source: string;
};

export type BazaarService = { host: string; resources: number; calls: number; payers: number };

export type BazaarData = {
  as_of: string;
  resources: number;
  services: number;
  calls_30d: number;
  networks: Record<string, number>;
  median_price_usd: number | null;
  price_quartiles_usd: number[] | null;
  top_services: BazaarService[];
  other_services: { services: number; resources: number; calls: number };
  top_share: Record<string, number | null>;
  source: string;
};
