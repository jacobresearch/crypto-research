/** The stablecoin_market signal's metadata, written by market-terminal/app/ingestion/stablecoins.py. */
export type StablecoinMarketData = {
  as_of: string;
  /** Every stablecoin DefiLlama tracks, US$ billions. */
  total_usd_bn: number;
  coin_count: number;
  /** The largest stablecoins, largest first. */
  issuers: {
    id: string;
    name: string;
    symbol: string;
    /** The currency it tracks, e.g. "USD". */
    peg: string;
    mechanism: string;
    supply_usd_bn: number;
    /** Change in supply over 30 days, or null if there is no figure from a month ago. */
    change_30d_pct: number | null;
    chain_count: number;
  }[];
  other_issuers: { count: number; supply_usd_bn: number };
  /** [backing, US$ billions], largest first. */
  backing: [string, number][];
  /** [chain, US$ billions], largest first. */
  chains: [string, number][];
  other_chains: { count: number; supply_usd_bn: number };
  /** Symbol to {month (YYYY-MM): US$ billions at month end}, for the largest coins. */
  issuer_history: Record<string, Record<string, number>>;
  source: string;
};
