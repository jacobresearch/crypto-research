/** Signals written by market-terminal/app/ingestion/{bitcoin_network,protocol_revenue,hyperliquid_markets,token_returns,strategy_bitcoin}.py. */

export type BitcoinNetworkData = {
  as_of: string;
  sources: { mempool: string; blockchain: string; defillama: string };
  latest_adjustment: { date: string; difficulty_t: number };
  /** YYYY-MM to difficulty (trillions) in effect at the month's end. */
  difficulty_month_end_t: Record<string, number>;
  /** Year to difficulty (trillions) in effect on 1 January. */
  difficulty_year_start_t: Record<string, number>;
  daily_through: string | null;
  monthly: Record<string, { days: number; transactions: number; fees_usd: number; revenue_usd: number }>;
  btc_price_year_start: Record<string, number>;
  btc_price_now: { usd: number; date: string } | null;
};

export type ProtocolRevenue = {
  slug: string;
  name: string;
  monthly: { fees: Record<string, number>; revenue: Record<string, number>; holders: Record<string, number> };
  last_365d: { fees: number; revenue: number; holders: number };
  has_holders: boolean;
};
export type ProtocolRevenueData = { as_of: string; source: string; protocols: ProtocolRevenue[]; missing: string[] };

export type HyperliquidMarketsData = {
  as_of: string;
  source: string;
  latest: { dex: string; name: string; volume_24h_usd: number; open_interest_usd: number; markets: number }[];
  names: Record<string, string>;
  daily: { date: string; taken_at: string; volume_usd: Record<string, number> }[];
  total_24h_usd: number;
};

export type TokenReturnsData = {
  as_of: string;
  year: number;
  prev_year: number;
  sources: { coingecko: string; defillama: string };
  min_market_cap_usd_bn: number;
  tokens: {
    id: string;
    symbol: string;
    name: string;
    market_cap_usd_bn: number;
    ytd_pct: number | null;
    prev_year_pct: number | null;
  }[];
};

export type StrategyPnlData = {
  as_of: string;
  source: string;
  quarters: { quarter: string; end: string; usd_bn: number; calculated: boolean; formula?: string }[];
  fair_value_usd_bn: Record<string, number>;
  estimate: {
    quarter: string;
    end: string;
    complete: boolean;
    usd_bn: number;
    fair_value_start_usd_bn: number;
    price_start: number;
    price_end: number;
    price_date: string;
    formula: string;
  } | null;
};
